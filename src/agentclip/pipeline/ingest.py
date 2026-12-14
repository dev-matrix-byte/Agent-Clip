"""Video download and 16kHz mono audio extraction with workspace caching."""

import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from agentclip.config import Settings
from agentclip.utils import has_audio_stream

_YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_video_id(source: str) -> str:
    """Extract a stable workspace key from a YouTube URL or local file path."""
    path = Path(source)
    if path.exists():
        return re.sub(r"[^A-Za-z0-9_-]+", "_", path.stem) or "local_video"

    parsed = urlparse(source)
    host = parsed.netloc.lower()
    if "youtu.be" in host:
        candidate = parsed.path.strip("/").split("/")[0]
        if _YOUTUBE_ID_RE.match(candidate):
            return candidate
    if "youtube.com" in host:
        qs = parse_qs(parsed.query)
        if "v" in qs and _YOUTUBE_ID_RE.match(qs["v"][0]):
            return qs["v"][0]
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 2 and parts[0] in {"shorts", "embed", "live"}:
            if _YOUTUBE_ID_RE.match(parts[1]):
                return parts[1]

    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", source).strip("_")
    return slug[:32] or "video"


def extract_audio_wav(source_mp4: Path, audio_wav: Path, sample_rate: int = 16000) -> Path:
    """Extract a lightweight 16kHz mono WAV for fast CPU transcription."""
    if has_audio_stream(source_mp4):
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(source_mp4),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "-c:a",
            "pcm_s16le",
            str(audio_wav),
        ]
    else:
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"anullsrc=r={sample_rate}:cl=mono",
            "-t",
            "1",
            "-c:a",
            "pcm_s16le",
            str(audio_wav),
        ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return audio_wav


def ingest_video(source: str, settings: Settings) -> tuple[str, Path, Path, dict]:
    """Download (or copy local) video and extract 16kHz mono audio, cached by video_id."""
    video_id = extract_video_id(source)
    work_dir = settings.paths.workspace_dir / video_id
    work_dir.mkdir(parents=True, exist_ok=True)

    source_mp4 = work_dir / "source.mp4"
    audio_wav = work_dir / "audio.wav"
    meta_path = work_dir / "metadata.json"

    if source_mp4.exists() and meta_path.exists():
        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        if not audio_wav.exists():
            extract_audio_wav(source_mp4, audio_wav, settings.ingest.audio_sample_rate)
        return video_id, source_mp4, audio_wav, metadata

    local_path = Path(source)
    if local_path.exists():
        shutil.copy2(local_path, source_mp4)
        metadata = {"id": video_id, "title": local_path.stem, "source": str(local_path)}
    else:
        fmt = (
            f"bv*[height<={settings.ingest.max_height}][vcodec^=avc]+ba[ext=m4a]/"
            f"b[height<={settings.ingest.max_height}][ext=mp4]/b[ext=mp4]/b"
        )
        cmd = [
            "yt-dlp",
            "--no-playlist",
            "--merge-output-format",
            "mp4",
            "-f",
            fmt,
            "--write-info-json",
            "-o",
            str(source_mp4),
        ]
        # Limit download size to prevent RAM exhaustion on large videos
        if settings.ingest.max_filesize:
            cmd.extend(["--max-filesize", settings.ingest.max_filesize])
        if settings.ingest.prefer_free_formats:
            cmd.extend(["--prefer-free-formats"])
        cmd.append(source)
        subprocess.run(cmd, check=True)
        info_json = work_dir / "source.info.json"
        if info_json.exists():
            raw_info = json.loads(info_json.read_text(encoding="utf-8"))
            metadata = {
                "id": video_id,
                "title": raw_info.get("title", video_id),
                "duration": raw_info.get("duration"),
                "uploader": raw_info.get("uploader"),
                "source": source,
            }
        else:
            metadata = {"id": video_id, "title": video_id, "source": source}

    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    if not audio_wav.exists():
        extract_audio_wav(source_mp4, audio_wav, settings.ingest.audio_sample_rate)
    return video_id, source_mp4, audio_wav, metadata
