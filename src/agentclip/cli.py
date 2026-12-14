"""CLI entry point for AgentClip."""

import gc
import json
import shutil
import subprocess
from pathlib import Path

import httpx
import typer
from rich.console import Console
from rich.table import Table

from agentclip.config import load_settings
from agentclip.models import KeepSegment, PipelineSummary, RenderedClip
from agentclip.pipeline.captions import generate_ass_subtitles
from agentclip.pipeline.highlight import select_highlights
from agentclip.pipeline.ingest import extract_video_id, ingest_video
from agentclip.pipeline.render import quick_cut as render_quick_cut
from agentclip.pipeline.render import render_clip
from agentclip.pipeline.timeline import build_keep_segments
from agentclip.pipeline.transcribe import transcribe_audio
from agentclip.utils import get_video_duration, has_audio_stream

def _show_all_help() -> None:
    """Show help for all subcommands."""
    from typer.testing import CliRunner

    runner = CliRunner()

    # Print main help
    result = runner.invoke(app, ["--help"])
    console.print(result.output)
    console.print()

    # Print each subcommand's help
    for cmd_name in ["doctor", "quick-cut", "download-segment", "run"]:
        console.print(f"[bold cyan]{'='*60}[/bold cyan]")
        console.print(f"[bold cyan]agentclip {cmd_name} --help[/bold cyan]")
        console.print(f"[bold cyan]{'='*60}[/bold cyan]")
        result = runner.invoke(app, [cmd_name, "--help"])
        console.print(result.output)
        console.print()


app = typer.Typer(
    help="AgentClip: YouTube-to-Shorts local CPU pipeline.",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help", "--help-all"]},
)
console = Console()


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    help_all: bool = typer.Option(
        False, "--help-all", help="Show help for all subcommands"
    ),
) -> None:
    """AgentClip: YouTube-to-Shorts local CPU pipeline."""
    if help_all:
        _show_all_help()
        ctx.exit()
    if ctx.invoked_subcommand is None:
        console.print(app.get_help(ctx))


@app.command()
def doctor(
    config: Path | None = typer.Option(None, "--config", "-c", help="Path to config.toml"),
) -> None:
    """Check required system tools and optional Ollama availability."""
    settings = load_settings(config)
    table = Table(title="AgentClip Environment Check")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Details")

    for binary in ("ffmpeg", "yt-dlp"):
        found = shutil.which(binary)
        table.add_row(
            binary,
            "OK" if found else "MISSING",
            found or "Install and ensure it is on PATH",
        )

    ollama_status = "UNREACHABLE (fallback mode)"
    try:
        resp = httpx.get(f"{settings.highlight.ollama_url.rstrip('/')}/api/tags", timeout=2.0)
        if resp.status_code == 200:
            models = [m.get("name", "") for m in resp.json().get("models", [])]
            ollama_status = f"OK ({len(models)} models)"
    except Exception:
        pass
    table.add_row("ollama", ollama_status, settings.highlight.ollama_url)

    fonts = list(settings.paths.fonts_dir.glob("*.ttf")) + list(
        settings.paths.fonts_dir.glob("*.otf")
    )
    table.add_row(
        "fonts",
        "OK" if fonts else "MISSING",
        f"{len(fonts)} font(s) in {settings.paths.fonts_dir}",
    )
    console.print(table)


@app.command("quick-cut")
def quick_cut_cmd(
    source: str = typer.Argument(..., help="YouTube URL or local MP4 path"),
    start: float = typer.Option(0.0, "--start", "-s", help="Start time in seconds"),
    duration: float = typer.Option(30.0, "--duration", "-d", help="Clip duration in seconds"),
    config: Path | None = typer.Option(None, "--config", "-c", help="Path to config.toml"),
) -> None:
    """Milestone 1: Download/read video and export a single 9:16 clip without AI."""
    settings = load_settings(config)
    video_id, source_mp4, _, _ = ingest_video(source, settings)
    out_mp4 = settings.paths.output_dir / video_id / "quick_cut.mp4"
    console.print(f"[cyan]Rendering 9:16 quick cut[/cyan] -> {out_mp4}")
    render_quick_cut(source_mp4, start, duration, out_mp4, settings)
    console.print(f"[green]Done:[/green] {out_mp4}")


@app.command("download-segment")
def download_segment_cmd(
    source: str = typer.Argument(..., help="YouTube URL"),
    start: float = typer.Option(0.0, "--start", "-s", help="Start time in seconds"),
    end: float = typer.Option(0.0, "--end", "-e", help="End time in seconds (0 = to end)"),
    duration: float = typer.Option(0.0, "--duration", "-d", help="Alternative to --end: duration in seconds"),
    keep_original_ratio: bool = typer.Option(False, "--keep-ratio", "-k", help="Keep original aspect ratio (don't crop to 9:16)"),
    output: Path | None = typer.Option(None, "--output", "-o", help="Output file path (default: output/<video_id>/segment.mp4)"),
    config: Path | None = typer.Option(None, "--config", "-c", help="Path to config.toml"),
) -> None:
    """Download a specific segment from a YouTube video using start/end timestamps.

    Examples:
      agentclip download-segment "https://youtube.com/watch?v=ID" --start 30 --end 90
      agentclip download-segment "https://youtube.com/watch?v=ID" --start 30 --duration 60
      agentclip download-segment "https://youtube.com/watch?v=ID" --start 30 --end 90 --keep-ratio
    """
    settings = load_settings(config)

    # Calculate end time from duration if end not provided
    if end == 0.0 and duration > 0.0:
        end = start + duration

    if end <= start and end != 0.0:
        console.print("[red]Error:[/red] --end must be greater than --start (or use --duration)")
        raise typer.Exit(code=1)

    video_id = extract_video_id(source)
    work_dir = settings.paths.workspace_dir / video_id
    work_dir.mkdir(parents=True, exist_ok=True)
    source_mp4 = work_dir / "source.mp4"

    # Download or use cached video
    if not source_mp4.exists():
        local_path = Path(source)
        if local_path.exists():
            console.print("[cyan]Copying local video...[/cyan]")
        else:
            console.print("[cyan]Downloading video...[/cyan]")
        _, source_mp4, _, _ = ingest_video(source, settings)
    else:
        console.print("[cyan]Using cached video...[/cyan]")

    # Determine output path
    if output is None:
        out_dir = settings.paths.output_dir / video_id
        out_dir.mkdir(parents=True, exist_ok=True)
        out_mp4 = out_dir / "segment.mp4"
    else:
        out_mp4 = output
        out_mp4.parent.mkdir(parents=True, exist_ok=True)

    # Build ffmpeg command for segment extraction
    has_audio = has_audio_stream(source_mp4)

    # Get video duration for open-ended segments
    video_duration = get_video_duration(source_mp4)
    if end == 0.0 and video_duration > 0:
        end = video_duration

    if keep_original_ratio:
        # Just extract segment without re-encoding (fast, preserves quality)
        cmd = [
            "ffmpeg", "-y",
            "-ss", str(start),
            "-i", str(source_mp4),
        ]
        if end > 0:
            cmd.extend(["-t", str(end - start)])
        cmd.extend(["-c", "copy", str(out_mp4)])
        console.print(f"[cyan]Extracting segment (original ratio)...[/cyan]")
    else:
        # Extract and convert to 9:16 (1080x1920)
        if end > start:
            seg = KeepSegment(orig_start=start, orig_end=end, new_start=0.0)
        else:
            console.print("[red]Error:[/red] Invalid segment duration")
            raise typer.Exit(code=1)
        console.print(f"[cyan]Rendering 9:16 segment...[/cyan]")
        render_clip(source_mp4, [seg], out_mp4, settings, ass_path=None)
        console.print(f"[green]Done:[/green] {out_mp4}")
        return

    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    console.print(f"[green]Done:[/green] {out_mp4}")


@app.command()
def run(
    source: str = typer.Argument(..., help="YouTube URL or local MP4 path"),
    config: Path | None = typer.Option(None, "--config", "-c", help="Path to config.toml"),
    framing: str | None = typer.Option(
        None, "--framing", help="Override framing mode: center or blurred_bg"
    ),
    max_clips: int | None = typer.Option(
        None, "--max-clips", "-n", help="Maximum number of clips to generate (overrides config)"
    ),
) -> None:
    """Run the full sequential AgentClip pipeline from source to vertical clips."""
    settings = load_settings(config)
    if framing:
        settings.render.framing_mode = framing
    if max_clips is not None:
        settings.highlight.max_clips = max_clips

    console.print("[bold cyan]1/5 Ingesting video...[/bold cyan]")
    video_id, source_mp4, audio_wav, metadata = ingest_video(source, settings)
    work_dir = settings.paths.workspace_dir / video_id
    out_dir = settings.paths.output_dir / video_id
    out_dir.mkdir(parents=True, exist_ok=True)
    console.print(f"Video: {metadata.get('title', video_id)} ({video_id})")

    console.print("[bold cyan]2/5 Transcribing audio (CPU int8)...[/bold cyan]")
    words = transcribe_audio(audio_wav, work_dir, settings)
    console.print(f"Transcribed {len(words)} words.")

    console.print("[bold cyan]3/5 Selecting highlights & scoring virality...[/bold cyan]")
    candidates = select_highlights(words, settings, audio_wav=audio_wav)
    if not candidates:
        console.print("[yellow]No clip candidates met duration constraints.[/yellow]")
        raise typer.Exit(code=1)

    summary = PipelineSummary(video_id=video_id, source_url=source)
    for idx, cand in enumerate(candidates, start=1):
        console.print(
            f"[bold cyan]4-5/5 Rendering clip {idx}/{len(candidates)}[/bold cyan] "
            f"({cand.title}, score={cand.score}/100)"
        )
        segments, remapped_words = build_keep_segments(
            words,
            clip_start=cand.start,
            clip_end=cand.end,
            max_gap=settings.timeline.max_silence_gap,
            edge_pad=settings.timeline.edge_pad_seconds,
        )
        ass_path = work_dir / f"clip_{idx:02d}.ass"
        generate_ass_subtitles(remapped_words, ass_path, settings)

        out_mp4 = out_dir / f"clip_{idx:02d}.mp4"
        render_clip(source_mp4, segments, out_mp4, settings, ass_path=ass_path)
        total_dur = round(sum(s.duration for s in segments), 2)
        summary.clips.append(
            RenderedClip(
                index=idx,
                title=cand.title,
                path=str(out_mp4),
                duration=total_dur,
                score=cand.score,
                reason=cand.reason,
                virality=cand.virality,
            )
        )

        # Explicit cleanup between clips to prevent RAM exhaustion on large videos
        gc.collect()

    summary_path = out_dir / "summary.json"
    summary_path.write_text(summary.model_dump_json(indent=2), encoding="utf-8")
    console.print(f"[bold green]Finished![/bold green] Summary -> {summary_path}")
