"""Unit tests for AgentClip core pipeline logic."""

from pathlib import Path

from agentclip.config import Settings, load_settings
from agentclip.models import Word
from agentclip.pipeline.captions import chunk_words_into_phrases, generate_ass_subtitles
from agentclip.pipeline.highlight import (
    compute_virality_score,
    select_highlights,
    snap_to_word_boundaries,
)
from agentclip.pipeline.ingest import extract_video_id
from agentclip.pipeline.timeline import build_keep_segments


def test_extract_video_id_variants() -> None:
    assert extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("https://youtu.be/dQw4w9WgXcQ?t=12") == "dQw4w9WgXcQ"
    assert extract_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_load_settings_defaults(tmp_path: Path) -> None:
    settings = load_settings(tmp_path / "missing.toml")
    assert settings.render.width == 1080
    assert settings.render.height == 1920
    assert settings.transcribe.compute_type == "int8"


def test_virality_score_penalties() -> None:
    settings = Settings()
    strong_words = [Word(text="Stop", start=1.0, end=1.4), Word(text="doing", start=1.5, end=1.8)]
    weak_words = [Word(text="And", start=1.0, end=1.3), Word(text="then", start=1.4, end=1.7)]

    strong = compute_virality_score(
        strong_words, duration=35.0, hook=5, payoff=4, emotion=4, clarity=5, settings=settings
    )
    weak = compute_virality_score(
        weak_words, duration=12.0, hook=5, payoff=4, emotion=4, clarity=5, settings=settings
    )
    assert strong.weak_start_penalty == 0
    assert weak.weak_start_penalty == 8
    assert weak.duration_penalty > 0
    assert strong.total > weak.total


def test_snap_to_word_boundaries() -> None:
    words = [
        Word(text="Hello", start=10.0, end=10.4),
        Word(text="world", start=10.5, end=11.0),
        Word(text="today", start=11.2, end=11.7),
    ]
    s, e, matched = snap_to_word_boundaries(10.1, 11.6, words, start_pad=0.15, end_pad=0.25)
    assert s == 9.85
    assert e == 11.95
    assert len(matched) == 3


def test_timeline_trims_silence_and_remaps_words() -> None:
    words = [
        Word(text="First", start=10.0, end=10.4),
        Word(text="part.", start=10.5, end=11.0),
        # 2.0s dead air silence between 11.0 and 13.0
        Word(text="Second", start=13.0, end=13.5),
        Word(text="part.", start=13.6, end=14.0),
    ]
    segments, remapped = build_keep_segments(
        words, clip_start=9.8, clip_end=14.2, max_gap=0.45, edge_pad=0.08
    )
    assert len(segments) == 2
    assert segments[0].new_start == 0.0
    # Second segment should start right after first segment duration
    assert abs(segments[1].new_start - segments[0].duration) < 0.01
    # Remapped "Second" must be shifted earlier by the removed silence
    assert remapped[2].start < 2.0


def test_generate_ass_subtitles(tmp_path: Path) -> None:
    settings = Settings()
    words = [
        Word(text="Build", start=0.0, end=0.3),
        Word(text="faster", start=0.35, end=0.7),
        Word(text="now!", start=0.75, end=1.1),
        Word(text="Today", start=1.5, end=1.9),
    ]
    phrases = chunk_words_into_phrases(words, max_words=3, max_chars=20, pause_break=0.25)
    assert len(phrases) == 2
    ass_path = tmp_path / "test.ass"
    generate_ass_subtitles(words, ass_path, settings)
    content = ass_path.read_text(encoding="utf-8")
    assert "PlayResX: 1080" in content
    assert "PlayResY: 1920" in content
    assert "Dialogue: 0," in content
    assert "\\fscx112\\fscy112" in content


def test_timeline_clamped_edge_pad_gap() -> None:
    words = [
        Word(text="One", start=1.0, end=1.4),
        Word(text="Two", start=1.8, end=2.2),
    ]
    # Gap between One (1.4) and Two (1.8) is 0.40s <= 0.45s, even if clip_end clamps block_end
    segments, remapped = build_keep_segments(
        words, clip_start=1.0, clip_end=2.22, max_gap=0.45, edge_pad=0.2
    )
    assert len(segments) == 1
    assert len(remapped) == 2


def test_select_highlights_heuristic_and_dedup() -> None:
    settings = Settings()
    settings.highlight.ollama_url = "http://127.0.0.1:1"  # force offline fallback
    words = [
        Word(text=f"word{i}", start=float(i), end=float(i) + 0.6)
        for i in range(45)
    ]
    clips = select_highlights(words, settings)
    assert len(clips) >= 1
    assert 0 <= clips[0].score <= 100


def test_render_silent_portrait_video_and_cli_quick_cut(tmp_path: Path) -> None:
    import subprocess
    from typer.testing import CliRunner
    from agentclip.cli import app

    src = tmp_path / "silent_portrait.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "testsrc2=size=720x1280:rate=30:duration=3",
            "-c:v", "libx264", "-preset", "ultrafast", str(src),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    cfg = tmp_path / "config.toml"
    cfg.write_text(
        f'[paths]\nworkspace_dir = "{tmp_path / "ws"}"\n'
        f'output_dir = "{tmp_path / "out"}"\n'
        f'fonts_dir = "{Path("assets/fonts").resolve()}"\n',
        encoding="utf-8",
    )

    runner = CliRunner()
    res = runner.invoke(
        app,
        ["quick-cut", str(src), "--start", "0", "--duration", "2", "--config", str(cfg)],
    )
    assert res.exit_code == 0, res.output
    out_mp4 = tmp_path / "out" / "silent_portrait" / "quick_cut.mp4"
    assert out_mp4.exists()
    assert out_mp4.stat().st_size > 0


def test_cli_download_segment_keep_ratio(tmp_path: Path) -> None:
    import subprocess
    from typer.testing import CliRunner
    from agentclip.cli import app

    # Create a test video
    src = tmp_path / "test_video.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "testsrc2=size=720x1280:rate=30:duration=5",
            "-c:v", "libx264", "-preset", "ultrafast", str(src),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    cfg = tmp_path / "config.toml"
    cfg.write_text(
        f'[paths]\nworkspace_dir = "{tmp_path / "ws"}"\n'
        f'output_dir = "{tmp_path / "out"}"\n'
        f'fonts_dir = "{Path("assets/fonts").resolve()}"\n',
        encoding="utf-8",
    )

    runner = CliRunner()
    out_mp4 = tmp_path / "segment.mp4"
    res = runner.invoke(
        app,
        [
            "download-segment", str(src),
            "--start", "1", "--duration", "2",
            "--keep-ratio", "--output", str(out_mp4),
            "--config", str(cfg),
        ],
    )
    assert res.exit_code == 0, res.output
    assert out_mp4.exists()
    assert out_mp4.stat().st_size > 0


def test_cli_download_segment_9x16(tmp_path: Path) -> None:
    import subprocess
    from typer.testing import CliRunner
    from agentclip.cli import app

    # Create a test video
    src = tmp_path / "test_video2.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "testsrc2=size=720x1280:rate=30:duration=5",
            "-c:v", "libx264", "-preset", "ultrafast", str(src),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    cfg = tmp_path / "config.toml"
    cfg.write_text(
        f'[paths]\nworkspace_dir = "{tmp_path / "ws"}"\n'
        f'output_dir = "{tmp_path / "out"}"\n'
        f'fonts_dir = "{Path("assets/fonts").resolve()}"\n',
        encoding="utf-8",
    )

    runner = CliRunner()
    out_mp4 = tmp_path / "segment_9x16.mp4"
    res = runner.invoke(
        app,
        [
            "download-segment", str(src),
            "--start", "1", "--end", "3",
            "--output", str(out_mp4),
            "--config", str(cfg),
        ],
    )
    assert res.exit_code == 0, res.output
    assert out_mp4.exists()
    assert out_mp4.stat().st_size > 0

