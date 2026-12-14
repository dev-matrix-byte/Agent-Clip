# AgentClip

CPU-friendly, 100% free & open-source pipeline that turns YouTube URLs (or local MP4s) into `1080x1920` (9:16) short-form clips with dead-air silence trimming, loudness normalization, virality scoring, and burned-in active-word `.ass` captions.

---

## Quick Start (Beginner Friendly)

### 1. Prerequisites (Install Once)

**Ubuntu / Debian:**
```bash
sudo apt update && sudo apt install -y ffmpeg yt-dlp python3 python3-venv python3-pip
```

**macOS (Homebrew):**
```bash
brew install ffmpeg yt-dlp python3
```

**Windows (Scoop):**
```bash
scoop install ffmpeg yt-dlp python
```

**Optional: Ollama (for AI-powered highlight selection)**
```bash
# Linux/macOS
curl -fsSL https://ollama.com/install.sh | sh
ollama serve &
ollama pull qwen2.5:3b
```
*Without Ollama, AgentClip uses a built-in heuristic fallback (still works!)*

---

### 2. Install AgentClip

```bash
# Clone the repository
git clone https://github.com/yourusername/AgentClip.git
cd AgentClip

# Create virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# Install AgentClip with all dependencies
pip install -e ".[dev,gui]"
```

> **What does `-e ".[dev,gui]"` mean?**
> - `-e` = editable mode (changes to code take effect immediately)
> - `dev` = includes testing tools (pytest)
> - `gui` = includes PySide6 for the graphical interface

---

### 3. Verify Installation

```bash
# Check all dependencies
agentclip doctor
```

Expected output:
```
┏━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Component ┃ Status                      ┃ Details                   ┃
┡━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ ffmpeg    │ OK                          │ /usr/bin/ffmpeg           │
│ yt-dlp    │ OK                          │ /usr/local/bin/yt-dlp     │
│ ollama    │ OK (3 models)               │ http://localhost:11434    │
│ fonts     │ OK                          │ 1 font(s) in assets/fonts │
└───────────┴─────────────────────────────┴───────────────────────────┘
```

---

## Usage Examples

### CLI - Full Pipeline (AI-powered)

```bash
# Generate clips from a YouTube video
agentclip run "https://www.youtube.com/watch?v=VIDEO_ID"

# Generate only 3 clips instead of default 5
agentclip run "https://www.youtube.com/watch?v=VIDEO_ID" --max-clips 3

# Use blurred background framing (more RAM)
agentclip run "https://youtube.com/watch?v=VIDEO_ID" --framing blurred_bg
```

### CLI - Quick Cut (No AI, Fast)

```bash
# Extract a 30-second 9:16 clip starting at 10s
agentclip quick-cut "https://youtube.com/watch?v=VIDEO_ID" --start 10 --duration 30

# From local file
agentclip quick-cut "./my_video.mp4" --start 0 --duration 15
```

### CLI - Download Specific Segment

```bash
# Extract 30-90s from YouTube (keeps original ratio, fast)
agentclip download-segment "https://youtube.com/watch?v=ID" --start 30 --end 90 --keep-ratio

# Extract with duration instead of end time
agentclip download-segment "https://youtube.com/watch?v=ID" --start 30 --duration 60

# Convert to 9:16 vertical (1080x1920)
agentclip download-segment "https://youtube.com/watch?v=ID" --start 30 --end 90

# Custom output path
agentclip download-segment "https://youtube.com/watch?v=ID" --start 30 --end 90 -o ./my_clip.mp4
```

### GUI - Visual Interface

```bash
# Launch the graphical interface
agentclip-gui
```

**GUI Features:**
- Drag & drop YouTube URLs or local files
- Visual pipeline progress (5 stages)
- Settings panel for all options
- Results gallery with metadata
- Built-in "Doctor" check

---

## Configuration

Edit `config.toml` to customize behavior:

```toml
# Download up to 1080p source, limit file size
[ingest]
max_height = 1080
max_filesize = "500M"
prefer_free_formats = true

# Transcription settings
[transcribe]
model_size = "base.en"      # tiny.en / base.en / small.en / medium.en
compute_type = "int8"       # int8 (CPU), float16 (GPU)
cpu_threads = 4

# AI Highlights
[highlight]
ollama_url = "http://localhost:11434"
ollama_model = "qwen2.5:3b"
max_clips = 5               # Max clips to generate
min_clip_seconds = 15.0
max_clip_seconds = 75.0

# Output: 1080x1920 (9:16) for Shorts/TikTok/Reels
[render]
width = 1080
height = 1920
framing_mode = "center"     # "center" or "blurred_bg"
video_codec = "libx264"
crf = 21                    # 18-23 (lower = better quality)
preset = "veryfast"
threads = 4
```

---

## Output Structure

```
workspace/<video_id>/
├── source.mp4          # Cached source video
├── audio.wav           # 16kHz mono audio
├── transcript.json     # Word-level timestamps
├── metadata.json       # Video info
└── clip_XX.ass         # Generated subtitles

output/<video_id>/
├── clip_01.mp4         # Rendered vertical clips
├── clip_02.mp4
└── summary.json        # Clip metadata (title, duration, score)
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `ffmpeg not found` | Install ffmpeg: `sudo apt install ffmpeg` |
| `yt-dlp not found` | Install yt-dlp: `pip install yt-dlp` or `sudo apt install yt-dlp` |
| `ModuleNotFoundError: agentclip` | Run `pip install -e .` from project root |
| `Ollama connection refused` | Start Ollama: `ollama serve &` |
| `Out of memory` | See [RAM Optimization](#ram-optimization-guide-for-8gb-systems) below |
| `No clips generated` | Video may be too short or silent; try `--max-clips 1` |

---

## RAM Optimization Guide (for 8GB Systems)

If you encounter OOM (out of memory) errors on large videos:

```toml
[ingest]
max_height = 1080
max_filesize = "300M"      # Cap download size
prefer_free_formats = true

[render]
framing_mode = "center"    # Avoid "blurred_bg" (doubles frame buffers)
threads = 1                # Single thread = minimal frame buffers
preset = "slow"            # Better quality, negligible RAM cost
crf = 18                   # Visually transparent quality
```

**Key RAM savers (in order of impact):**
1. `render.threads = 1` — removes 3× frame buffer copies
2. `render.framing_mode = "center"` — avoids split+blur+overlay
3. `ingest.max_filesize = "300M"` — guarantees source fits in RAM
4. `render.preset = "slow"` — better compression, no RAM penalty

---

## Development

```bash
# Run tests
pytest -v

# Type checking
mypy src/agentclip

# Lint
ruff check src/agentclip

# Format code
ruff format src/agentclip
```

---

## License

MIT — 100% free & open-source. No paid APIs required.

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request


 
