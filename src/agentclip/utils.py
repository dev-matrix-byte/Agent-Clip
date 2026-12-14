"""Shared utility functions for AgentClip."""

import subprocess
from pathlib import Path


def has_audio_stream(video_path: Path) -> bool:
    """Return True if the media file contains at least one audio stream."""
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a",
            "-show_entries",
            "stream=index",
            "-of",
            "csv=p=0",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    return bool(proc.stdout.strip())


def get_video_duration(video_path: Path) -> float:
    """Get video duration in seconds using ffprobe."""
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=duration",
            "-of",
            "csv=p=0",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        return float(proc.stdout.strip())
    except (ValueError, TypeError):
        return 0.0


def escape_filter_path(path: Path) -> str:
    """Escape path characters for FFmpeg filtergraph arguments."""
    s = str(path.resolve())
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")