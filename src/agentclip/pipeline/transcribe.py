"""CPU-optimized word-level transcription with explicit memory cleanup."""

import gc
import json
from pathlib import Path

from agentclip.config import Settings
from agentclip.models import Word


def transcribe_audio(audio_wav: Path, work_dir: Path, settings: Settings) -> list[Word]:
    """Transcribe audio.wav into word-level timestamps and cache to transcript.json."""
    transcript_path = work_dir / "transcript.json"
    if transcript_path.exists():
        raw = json.loads(transcript_path.read_text(encoding="utf-8"))
        return [Word.model_validate(item) for item in raw]

    from faster_whisper import WhisperModel

    model = WhisperModel(
        settings.transcribe.model_size,
        device="cpu",
        compute_type=settings.transcribe.compute_type,
        cpu_threads=settings.transcribe.cpu_threads,
    )

    words: list[Word] = []
    try:
        segments, _ = model.transcribe(
            str(audio_wav),
            word_timestamps=True,
            vad_filter=True,
        )
        for segment in segments:
            if not segment.words:
                continue
            for w in segment.words:
                text = (w.word or "").strip()
                if not text:
                    continue
                words.append(
                    Word(
                        text=text,
                        start=round(float(w.start), 3),
                        end=round(max(float(w.start), float(w.end)), 3),
                        confidence=round(float(w.probability), 3)
                        if w.probability is not None
                        else None,
                    )
                )
    finally:
        # Free Whisper RAM before loading the local LLM.
        del model
        gc.collect()

    transcript_path.write_text(
        json.dumps([w.model_dump() for w in words], indent=2),
        encoding="utf-8",
    )
    return words
