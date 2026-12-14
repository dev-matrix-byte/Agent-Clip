"""AI highlight selection, virality scoring, and word-boundary snapping."""

import json
import math
import wave
from pathlib import Path
from typing import Iterable

import httpx

from agentclip.config import Settings
from agentclip.models import ClipCandidate, ViralityBreakdown, Word

_WEAK_OPENERS = {"and", "but", "so", "also", "because", "or", "um", "uh", "well"}


def chunk_words_by_time(
    words: list[Word],
    chunk_minutes: int = 8,
    overlap_minutes: int = 1,
) -> list[list[Word]]:
    """Split words into overlapping time chunks for small 3B-4B CPU LLMs."""
    if not words:
        return []
    chunk_sec = max(60.0, chunk_minutes * 60.0)
    overlap_sec = max(0.0, min(overlap_minutes * 60.0, chunk_sec * 0.5))
    step = chunk_sec - overlap_sec
    total_end = words[-1].end

    chunks: list[list[Word]] = []
    cursor = 0.0
    while cursor <= total_end:
        window_end = cursor + chunk_sec
        chunk = [w for w in words if w.end >= cursor and w.start <= window_end]
        if chunk:
            chunks.append(chunk)
        if window_end >= total_end:
            break
        cursor += step
    return chunks


def format_transcript_lines(words: list[Word], pause_split: float = 0.8) -> str:
    """Format words into compact `[start-end] text` lines for LLM prompting."""
    if not words:
        return ""
    lines: list[str] = []
    buf: list[Word] = []
    for w in words:
        if buf and (w.start - buf[-1].end > pause_split or len(buf) >= 18):
            lines.append(
                f"[{buf[0].start:.1f}-{buf[-1].end:.1f}] " + " ".join(x.text for x in buf)
            )
            buf = []
        buf.append(w)
    if buf:
        lines.append(
            f"[{buf[0].start:.1f}-{buf[-1].end:.1f}] " + " ".join(x.text for x in buf)
        )
    return "\n".join(lines)


def _measure_audio_energy_bonus(audio_wav: Path | None, start: float, end: float) -> int:
    """Compute a lightweight 0..6 energy bonus from 16kHz mono WAV RMS variance."""
    if audio_wav is None or not audio_wav.exists() or end <= start:
        return 0
    try:
        with wave.open(str(audio_wav), "rb") as wf:
            rate = wf.getframerate()
            width = wf.getsampwidth()
            channels = wf.getnchannels()
            if width != 2 or channels != 1 or rate <= 0:
                return 0
            start_frame = max(0, int(start * rate))
            num_frames = max(1, int((end - start) * rate))
            wf.setpos(min(start_frame, wf.getnframes()))
            raw = wf.readframes(num_frames)
        if len(raw) < 4:
            return 0
        samples = memoryview(raw).cast("h")
        step = max(1, len(samples) // 2000)
        sampled = samples[::step]
        rms = math.sqrt(sum(s * s for s in sampled) / len(sampled))
        if rms >= 3500:
            return 6
        if rms >= 2000:
            return 3
        return 0
    except Exception:
        return 0


def compute_virality_score(
    clip_words: list[Word],
    duration: float,
    hook: int,
    payoff: int,
    emotion: int,
    clarity: int,
    settings: Settings,
    audio_wav: Path | None = None,
) -> ViralityBreakdown:
    """Combine LLM 1-5 sub-scores with objective duration, opener, and energy checks."""
    h = max(1, min(5, hook))
    p = max(1, min(5, payoff))
    e = max(1, min(5, emotion))
    c = max(1, min(5, clarity))

    # Weighted 0-100 base score (hook and payoff carry highest weight).
    weighted = round(((h * 0.32 + p * 0.28 + e * 0.22 + c * 0.18) / 5.0) * 100)

    duration_penalty = 0
    if duration < settings.highlight.target_min_seconds:
        duration_penalty = int((settings.highlight.target_min_seconds - duration) * 1.5)
    elif duration > settings.highlight.target_max_seconds:
        duration_penalty = int((duration - settings.highlight.target_max_seconds) * 1.0)

    weak_start_penalty = 0
    if clip_words:
        first_clean = clip_words[0].text.lower().strip(".,!?\"'")
        if first_clean in _WEAK_OPENERS:
            weak_start_penalty = 8

    energy_bonus = 0
    if clip_words:
        energy_bonus = _measure_audio_energy_bonus(
            audio_wav, clip_words[0].start, clip_words[-1].end
        )

    total = max(0, min(100, weighted - duration_penalty - weak_start_penalty + energy_bonus))
    return ViralityBreakdown(
        hook=h,
        payoff=p,
        emotion=e,
        clarity=c,
        duration_penalty=duration_penalty,
        weak_start_penalty=weak_start_penalty,
        energy_bonus=energy_bonus,
        total=total,
    )


def snap_to_word_boundaries(
    start: float,
    end: float,
    words: list[Word],
    start_pad: float = 0.15,
    end_pad: float = 0.25,
) -> tuple[float, float, list[Word]]:
    """Snap raw LLM timestamps to nearest word edges with small breathing pads."""
    if not words:
        return max(0.0, start), max(start + 1.0, end), []

    first_word = min(words, key=lambda w: abs(w.start - start))
    last_word = min(words, key=lambda w: abs(w.end - end))
    if last_word.end <= first_word.start:
        return first_word.start, first_word.end, [first_word]

    snapped_start = max(0.0, round(first_word.start - start_pad, 3))
    snapped_end = round(last_word.end + end_pad, 3)
    in_range = [w for w in words if w.end >= snapped_start and w.start <= snapped_end]
    return snapped_start, snapped_end, in_range


def _safe_int(val: object, default: int = 3) -> int:
    """Coerce LLM JSON score values (int, float, or numeric str) to int."""
    if val is None or isinstance(val, bool):
        return default
    try:
        return int(round(float(val)))
    except (TypeError, ValueError):
        return default


def _ask_ollama_chunk(transcript_block: str, settings: Settings) -> list[dict]:
    prompt = (
        "Select up to 3 viral short-form clips (20-60s each) from this transcript.\n"
        "Return ONLY valid JSON: "
        '{"clips":[{"title":"...","hook":"...","start":0.0,"end":30.0,'
        '"hook_score":4,"payoff_score":4,"emotion_score":4,"clarity_score":4,"reason":"..."}]}\n'
        "Scores are integers 1-5.\n\n"
        f"{transcript_block}"
    )
    url = f"{settings.highlight.ollama_url.rstrip('/')}/api/generate"
    payload = {
        "model": settings.highlight.ollama_model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
    }
    with httpx.Client(timeout=120.0) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        parsed = json.loads(data.get("response", "{}"))
        clips = parsed.get("clips")
        return clips if isinstance(clips, list) else []


def unload_ollama(settings: Settings) -> None:
    """Explicitly unload the Ollama model from RAM before FFmpeg starts."""
    url = f"{settings.highlight.ollama_url.rstrip('/')}/api/generate"
    try:
        with httpx.Client(timeout=5.0) as client:
            client.post(
                url,
                json={"model": settings.highlight.ollama_model, "keep_alive": 0},
            )
    except Exception:
        pass


def _heuristic_fallback(words: list[Word], settings: Settings) -> list[dict]:
    """Deterministic fallback when Ollama is unavailable."""
    if not words:
        return []
    target = 35.0
    total_start = words[0].start
    total_end = words[-1].end
    if total_end - total_start <= settings.highlight.max_clip_seconds:
        return [
            {
                "title": "Main Highlight",
                "hook": " ".join(w.text for w in words[:8]),
                "start": total_start,
                "end": total_end,
                "hook_score": 4,
                "payoff_score": 4,
                "emotion_score": 3,
                "clarity_score": 4,
                "reason": "Heuristic fallback (Ollama unavailable)",
            }
        ]

    candidates: list[dict] = []
    cursor = total_start
    idx = 1
    while cursor + settings.highlight.min_clip_seconds <= total_end and idx <= settings.highlight.max_clips:
        end_t = min(total_end, cursor + target)
        win_words = [w for w in words if w.start >= cursor and w.end <= end_t]
        candidates.append(
            {
                "title": f"Clip {idx}",
                "hook": " ".join(w.text for w in win_words[:8]),
                "start": cursor,
                "end": end_t,
                "hook_score": 4,
                "payoff_score": 3,
                "emotion_score": 3,
                "clarity_score": 4,
                "reason": "Heuristic window (Ollama unavailable)",
            }
        )
        cursor += target + 5.0
        idx += 1
    return candidates


def _deduplicate_candidates(candidates: Iterable[ClipCandidate]) -> list[ClipCandidate]:
    """Keep non-overlapping clips, preferring higher virality scores."""
    ordered = sorted(candidates, key=lambda c: c.score, reverse=True)
    kept: list[ClipCandidate] = []
    for cand in ordered:
        overlaps = any(
            min(cand.end, other.end) - max(cand.start, other.start) > 5.0
            for other in kept
        )
        if not overlaps:
            kept.append(cand)
    return sorted(kept, key=lambda c: c.start)


def select_highlights(
    words: list[Word],
    settings: Settings,
    audio_wav: Path | None = None,
) -> list[ClipCandidate]:
    """Select, snap, and score candidate clips from word-level transcript."""
    if not words:
        return []

    raw_items: list[dict] = []
    used_ollama = False
    chunks = chunk_words_by_time(
        words,
        chunk_minutes=settings.highlight.chunk_minutes,
        overlap_minutes=settings.highlight.overlap_minutes,
    )
    try:
        for chunk in chunks:
            block = format_transcript_lines(chunk)
            if block:
                raw_items.extend(_ask_ollama_chunk(block, settings))
                used_ollama = True
    except Exception:
        raw_items = _heuristic_fallback(words, settings)
    finally:
        if used_ollama:
            unload_ollama(settings)

    if not raw_items:
        raw_items = _heuristic_fallback(words, settings)

    candidates: list[ClipCandidate] = []
    for item in raw_items:
        try:
            raw_start = float(item["start"])
            raw_end = float(item["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if raw_end <= raw_start:
            continue

        snapped_start, snapped_end, clip_words = snap_to_word_boundaries(
            raw_start,
            raw_end,
            words,
            start_pad=settings.highlight.start_pad_seconds,
            end_pad=settings.highlight.end_pad_seconds,
        )
        duration = snapped_end - snapped_start
        if duration < settings.highlight.min_clip_seconds or duration > settings.highlight.max_clip_seconds:
            continue

        breakdown = compute_virality_score(
            clip_words=clip_words,
            duration=duration,
            hook=_safe_int(item.get("hook_score", item.get("hook")), 3),
            payoff=_safe_int(item.get("payoff_score"), 3),
            emotion=_safe_int(item.get("emotion_score"), 3),
            clarity=_safe_int(item.get("clarity_score"), 3),
            settings=settings,
            audio_wav=audio_wav,
        )
        candidates.append(
            ClipCandidate(
                title=str(item.get("title", "Untitled Clip")).strip() or "Untitled Clip",
                hook=str(item.get("hook", "")).strip(),
                start=snapped_start,
                end=snapped_end,
                score=breakdown.total,
                reason=str(item.get("reason", "")).strip(),
                virality=breakdown,
            )
        )

    deduped = _deduplicate_candidates(candidates)
    deduped.sort(key=lambda c: c.score, reverse=True)
    return deduped[: settings.highlight.max_clips]
