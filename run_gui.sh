#!/usr/bin/env bash
# AgentClip GUI Launcher for XFCE / Headless Environments
# Uses Qt's minimal platform plugin (no display server required)

set -euo pipefail

cd "$(dirname "$0")"

# Use minimal platform for headless/XFCE compatibility
# This avoids the xcb-cursor0 dependency issue
export QT_QPA_PLATFORM=minimal

# Check for test mode
if [[ "${1:-}" == "--test" ]]; then
    exec .venv/bin/python -m agentclip.gui.main_window --test
else
    # Run the GUI
    exec .venv/bin/agentclip-gui "$@"
fi