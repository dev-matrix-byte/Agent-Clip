"""FFmpeg cut/concat, 9:16 framing, loudnorm, and .ass subtitle burn-in."""

import subprocess
from pathlib import Path

from agentclip.config import Settings
from agentclip.models import KeepSegment
from agentclip.utils import escape_filter_path, has_audio_stream


def _framing_filter(settings: Settings, input_label: str, output_label: str) -> str:
    w = settings.render.width
    h = settings.render.height
    if settings.render.framing_mode == "blurred_bg":
        return (
            f"[{input_label}]split=2[bg][fg];"
            f"[bg]scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},boxblur=20:5[bg_blur];"
            f"[fg]scale={w}:-2:force_original_aspect_ratio=decrease[fg_scaled];"
            f"[bg_blur][fg_scaled]overlay=(W-w)/2:(H-h)/2,setsar=1[{output_label}]"
        )
    return (
        f"[{input_label}]scale={w}:{h}:force_original_aspect_ratio=increase,"
        f"crop={w}:{h},setsar=1[{output_label}]"
    )


def render_clip(
    source_mp4: Path,
    segments: list[KeepSegment],
    output_mp4: Path,
    settings: Settings,
    ass_path: Path | None = None,
) -> Path:
    """Render a vertical 9:16 clip with silence cuts, loudnorm, and burned captions."""
    if not segments:
        raise ValueError("Cannot render clip with empty KeepSegment list")

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    has_audio = has_audio_stream(source_mp4)
    filter_parts: list[str] = []
    concat_inputs: list[str] = []

    for i, seg in enumerate(segments):
        filter_parts.append(
            f"[0:v]trim=start={seg.orig_start:.3f}:end={seg.orig_end:.3f},"
            f"setpts=PTS-STARTPTS[v{i}]"
        )
        if has_audio:
            filter_parts.append(
                f"[0:a]atrim=start={seg.orig_start:.3f}:end={seg.orig_end:.3f},"
                f"asetpts=PTS-STARTPTS[a{i}]"
            )
            concat_inputs.append(f"[v{i}][a{i}]")
        else:
            concat_inputs.append(f"[v{i}]")

    if len(segments) > 1:
        if has_audio:
            filter_parts.append(
                f"{''.join(concat_inputs)}concat=n={len(segments)}:v=1:a=1[vcat][acat]"
            )
            v_cur, a_cur = "vcat", "acat"
        else:
            filter_parts.append(
                f"{''.join(concat_inputs)}concat=n={len(segments)}:v=1:a=0[vcat]"
            )
            v_cur, a_cur = "vcat", None
    else:
        v_cur = "v0"
        a_cur = "a0" if has_audio else None

    filter_parts.append(_framing_filter(settings, v_cur, "vframed"))
    v_cur = "vframed"

    if ass_path is not None and ass_path.exists():
        ass_escaped = escape_filter_path(ass_path)
        fonts_escaped = escape_filter_path(settings.paths.fonts_dir)
        filter_parts.append(
            f"[{v_cur}]ass='{ass_escaped}':fontsdir='{fonts_escaped}'[vout]"
        )
        v_cur = "vout"
    else:
        filter_parts.append(f"[{v_cur}]null[vout]")
        v_cur = "vout"

    if has_audio and a_cur is not None:
        if settings.render.apply_loudnorm:
            filter_parts.append(f"[{a_cur}]loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
        else:
            filter_parts.append(f"[{a_cur}]anull[aout]")

    filter_complex = ";".join(filter_parts)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(source_mp4),
        "-filter_complex",
        filter_complex,
        "-map",
        f"[{v_cur}]",
    ]
    if has_audio:
        cmd.extend(["-map", "[aout]", "-c:a", "aac", "-b:a", settings.render.audio_bitrate])
    cmd.extend([
        "-c:v",
        settings.render.video_codec,
        "-preset",
        settings.render.preset,
        "-crf",
        str(settings.render.crf),
        "-threads",
        str(settings.render.threads),
        "-movflags",
        "+faststart",
        # Memory optimization flags for large source videos
        "-max_muxing_queue_size",
        "1024",
        "-avoid_negative_ts",
        "make_zero",
        "-fflags",
        "+genpts",
        str(output_mp4),
    ])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return output_mp4


def quick_cut(
    source_mp4: Path,
    start: float,
    duration: float,
    output_mp4: Path,
    settings: Settings,
) -> Path:
    """Milestone 1 helper: cut a single 9:16 segment without transcription/LLM."""
    seg = KeepSegment(orig_start=start, orig_end=start + duration, new_start=0.0)
    return render_clip(source_mp4, [seg], output_mp4, settings, ass_path=None)
