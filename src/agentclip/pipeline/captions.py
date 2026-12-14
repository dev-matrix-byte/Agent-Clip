"""Phrase chunking and .ass active-word subtitle generator."""

from pathlib import Path

from agentclip.config import Settings
from agentclip.models import Word

_PUNCT_BREAK = (".", "!", "?", ",", ";", ":")


def _format_ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centis = int(round((seconds - int(seconds)) * 100))
    if centis == 100:
        secs += 1
        centis = 0
    return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"


def _escape_ass(text: str) -> str:
    clean = text.replace("\r", " ").replace("\n", " ")
    return clean.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def chunk_words_into_phrases(
    words: list[Word],
    max_words: int = 3,
    max_chars: int = 20,
    pause_break: float = 0.25,
) -> list[list[Word]]:
    """Group remapped words into short 2-4 word readable caption chunks."""
    if not words:
        return []

    phrases: list[list[Word]] = []
    current: list[Word] = []

    for w in words:
        if current:
            gap = w.start - current[-1].end
            projected_len = len(" ".join(x.text for x in current)) + 1 + len(w.text)
            prev_punct = current[-1].text.endswith(_PUNCT_BREAK)
            if (
                len(current) >= max_words
                or projected_len > max_chars
                or gap > pause_break
                or prev_punct
            ):
                phrases.append(current)
                current = []
        current.append(w)

    if current:
        phrases.append(current)
    return phrases


def generate_ass_subtitles(
    words: list[Word],
    output_ass: Path,
    settings: Settings,
) -> Path:
    """Write an .ass subtitle file with active-word highlighting in 1080x1920 safe zone."""
    cfg = settings.captions
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {settings.render.width}\n"
        f"PlayResY: {settings.render.height}\n"
        "WrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{cfg.font_name},{cfg.font_size},{cfg.primary_color},"
        f"{cfg.highlight_color},{cfg.outline_color},&H80000000&,-1,0,0,0,"
        f"100,100,0,0,1,5,2,2,60,60,{cfg.margin_v},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    phrases = chunk_words_into_phrases(
        words,
        max_words=cfg.max_words_per_chunk,
        max_chars=cfg.max_chars_per_line,
        pause_break=cfg.pause_break_seconds,
    )

    events: list[str] = []
    for phrase in phrases:
        for idx, active_word in enumerate(phrase):
            evt_start = active_word.start
            if idx + 1 < len(phrase):
                evt_end = max(active_word.end, phrase[idx + 1].start)
            else:
                evt_end = active_word.end
            if evt_end <= evt_start:
                evt_end = evt_start + 0.08

            tokens: list[str] = []
            for j, w in enumerate(phrase):
                safe_text = _escape_ass(w.text)
                if j == idx:
                    tokens.append(
                        f"{{\\c{cfg.highlight_color}\\fscx112\\fscy112}}"
                        f"{safe_text}"
                        f"{{\\c{cfg.primary_color}\\fscx100\\fscy100}}"
                    )
                else:
                    tokens.append(safe_text)

            line_text = " ".join(tokens)
            events.append(
                f"Dialogue: 0,{_format_ass_time(evt_start)},{_format_ass_time(evt_end)},"
                f"Default,,0,0,0,,{line_text}"
            )

    output_ass.parent.mkdir(parents=True, exist_ok=True)
    output_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return output_ass
