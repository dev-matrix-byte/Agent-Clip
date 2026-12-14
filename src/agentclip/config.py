"""Configuration loader for AgentClip."""

from pathlib import Path
import tomllib
from pydantic import BaseModel


class PathsConfig(BaseModel):
    workspace_dir: Path = Path("workspace")
    output_dir: Path = Path("output")
    fonts_dir: Path = Path("assets/fonts")


class IngestConfig(BaseModel):
    max_height: int = 720
    audio_sample_rate: int = 16000
    max_filesize: str = "500M"
    prefer_free_formats: bool = True


class TranscribeConfig(BaseModel):
    backend: str = "faster-whisper"
    model_size: str = "base.en"
    compute_type: str = "int8"
    cpu_threads: int = 4


class HighlightConfig(BaseModel):
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    chunk_minutes: int = 8
    overlap_minutes: int = 1
    min_clip_seconds: float = 15.0
    max_clip_seconds: float = 75.0
    target_min_seconds: float = 20.0
    target_max_seconds: float = 60.0
    max_clips: int = 5
    start_pad_seconds: float = 0.15
    end_pad_seconds: float = 0.25


class TimelineConfig(BaseModel):
    max_silence_gap: float = 0.45
    edge_pad_seconds: float = 0.08


class CaptionsConfig(BaseModel):
    font_name: str = "Noto Sans"
    font_size: int = 76
    margin_v: int = 420
    max_words_per_chunk: int = 3
    max_chars_per_line: int = 20
    pause_break_seconds: float = 0.25
    highlight_color: str = "&H0000FFFF&"
    primary_color: str = "&H00FFFFFF&"
    outline_color: str = "&H00000000&"


class RenderConfig(BaseModel):
    width: int = 1080
    height: int = 1920
    framing_mode: str = "center"
    video_codec: str = "libx264"
    preset: str = "veryfast"
    crf: int = 21
    threads: int = 4
    audio_bitrate: str = "192k"
    apply_loudnorm: bool = True


class Settings(BaseModel):
    paths: PathsConfig = PathsConfig()
    ingest: IngestConfig = IngestConfig()
    transcribe: TranscribeConfig = TranscribeConfig()
    highlight: HighlightConfig = HighlightConfig()
    timeline: TimelineConfig = TimelineConfig()
    captions: CaptionsConfig = CaptionsConfig()
    render: RenderConfig = RenderConfig()


def load_settings(config_path: Path | None = None) -> Settings:
    """Load settings from config.toml if present, otherwise return defaults."""
    target = config_path or Path("config.toml")
    if not target.exists():
        return Settings()
    with target.open("rb") as f:
        raw = tomllib.load(f)
    return Settings.model_validate(raw)
