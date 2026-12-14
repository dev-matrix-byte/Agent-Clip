"""Main window for AgentClip GUI."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal, QObject, QThread, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QFont, QPixmap
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QSplitter, QStackedWidget, QMessageBox, QFileDialog, QApplication,
    QProgressBar, QPushButton, QRadioButton, QGroupBox, QDoubleSpinBox,
    QComboBox, QCheckBox, QScrollArea
)

from .styles import apply_stylesheet, COLORS, get_color
from .widgets import (
    CardWidget, PipelineStageWidget, ClipResultWidget,
    UrlInputWidget, SettingsPanel, LogWidget
)


class WorkerSignals(QObject):
    """Signals for the worker thread."""
    log = Signal(str, str)  # message, level
    stage_update = Signal(str, str)  # stage_id, status
    stage_progress = Signal(str, int)  # stage_id, progress
    finished = Signal(object)  # result or error
    clip_ready = Signal(dict)  # clip info
    error = Signal(str)


class PipelineWorker(QThread):
    """Worker thread for running the AgentClip pipeline."""

    def __init__(self, url: str, settings: dict, config_path: Optional[str] = None):
        super().__init__()
        self.url = url
        self.settings = settings
        self.config_path = config_path
        self.signals = WorkerSignals()
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            self._run_pipeline()
        except Exception as e:
            self.signals.error.emit(str(e))
            self.signals.finished.emit({"error": str(e)})

    def _run_pipeline(self):
        import os
        os.chdir("/home/dev_p/Projects/AgentClip")

        # Build command
        cmd = [sys.executable, "-m", "agentclip.cli", "run", self.url]

        if self.config_path:
            cmd.extend(["--config", self.config_path])

        framing = self.settings.get("framing_mode", "center")
        if framing != "center":
            cmd.extend(["--framing", framing])

        max_clips = self.settings.get("max_clips")
        if max_clips is not None:
            cmd.extend(["--max-clips", str(max_clips)])

        self.signals.log.emit(f"Starting AgentClip pipeline for: {self.url}", "info")
        self.signals.log.emit(f"Command: {' '.join(cmd)}", "debug")

        # Update stage: ingest
        self.signals.stage_update.emit("ingest", "running")
        self.signals.log.emit("Stage 1/5: Ingesting video...", "stage")

        # Run the pipeline
        env = os.environ.copy()
        env["PYTHONPATH"] = "/home/dev_p/Projects/AgentClip/src:" + env.get("PYTHONPATH", "")

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True,
            env=env,
            cwd="/home/dev_p/Projects/AgentClip"
        )

        current_stage = "ingest"
        stage_map = {
            "Ingesting": "ingest",
            "Transcribing": "transcribe",
            "Selecting highlights": "highlight",
            "Rendering clip": "render",
        }

        for line in iter(process.stdout.readline, ''):
            if self._cancelled:
                process.terminate()
                self.signals.log.emit("Pipeline cancelled by user", "warning")
                self.signals.finished.emit({"cancelled": True})
                return

            line = line.strip()
            if not line:
                continue

            self.signals.log.emit(line, "info")

            # Detect stage transitions
            for keyword, stage_id in stage_map.items():
                if keyword in line and stage_id != current_stage:
                    self.signals.stage_update.emit(current_stage, "complete")
                    self.signals.stage_update.emit(stage_id, "running")
                    current_stage = stage_id
                    break

            # Detect clip completion
            if "clip_" in line and ".mp4" in line and "Done" in line:
                # Extract clip info
                try:
                    parts = line.split()
                    clip_path = next((p for p in parts if p.endswith(".mp4")), None)
                    if clip_path:
                        self.signals.clip_ready.emit({"path": clip_path, "line": line})
                except Exception:
                    pass

        process.wait()

        if process.returncode == 0:
            self.signals.stage_update.emit(current_stage, "complete")
            self.signals.log.emit("Pipeline completed successfully!", "success")
            self.signals.finished.emit({"success": True})
        else:
            self.signals.stage_update.emit(current_stage, "error")
            self.signals.log.emit(f"Pipeline failed with exit code {process.returncode}", "error")
            self.signals.finished.emit({"error": f"Exit code {process.returncode}"})


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("AgentClip — YouTube to Shorts Pipeline")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)

        self.worker: Optional[PipelineWorker] = None
        self.current_settings = {}
        self.output_clips = []

        self._setup_ui()
        self._apply_theme()

    def _apply_theme(self):
        apply_stylesheet(QApplication.instance())

    def _setup_ui(self):
        # Central widget with main layout
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet(f"""
            QSplitter::handle {{
                background-color: {COLORS['border_default']};
            }}
            QSplitter::handle:hover {{
                background-color: {COLORS['border_focus']};
            }}
        """)
        main_layout.addWidget(splitter)

        # Left panel - Input & Pipeline
        left_panel = self._create_left_panel()
        splitter.addWidget(left_panel)

        # Right panel - Results & Logs
        right_panel = self._create_right_panel()
        splitter.addWidget(right_panel)

        # Set initial sizes (40% left, 60% right)
        splitter.setSizes([560, 840])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        # Status bar
        self.statusBar().setStyleSheet(f"""
            QStatusBar {{
                background-color: {COLORS['bg_secondary']};
                border-top: 1px solid {COLORS['border_default']};
                color: {COLORS['text_secondary']};
                font-size: 11px;
                padding: 4px 12px;
            }}
        """)
        self.statusBar().showMessage("Ready")

    def _create_left_panel(self) -> QWidget:
        panel = QWidget()
        panel.setFixedWidth(560)
        panel.setStyleSheet(f"background-color: {COLORS['bg_primary']};")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 24, 12, 24)
        layout.setSpacing(20)

        # Header
        header = QWidget()
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(8)

        title = QLabel("AgentClip")
        title.setProperty("class", "heading")
        title.setStyleSheet("font-size: 28px; font-weight: 700; letter-spacing: -0.5px;")
        header_layout.addWidget(title)

        subtitle = QLabel("YouTube → Vertical Shorts Pipeline")
        subtitle.setProperty("class", "subheading")
        header_layout.addWidget(subtitle)

        layout.addWidget(header)

        # URL Input
        self.url_input = UrlInputWidget()
        self.url_input.url_submitted.connect(self._on_url_submitted)
        layout.addWidget(self.url_input)

        # Pipeline stages
        stages_label = QLabel("PIPELINE")
        stages_label.setProperty("class", "caption")
        layout.addWidget(stages_label)

        self.stages = {}
        stage_data = [
            ("ingest", "1. Ingest", "Download video & extract audio"),
            ("transcribe", "2. Transcribe", "Word-level transcription (CPU)"),
            ("highlight", "3. Highlights", "AI clip selection & scoring"),
            ("timeline", "4. Timeline", "Silence trim & timestamp remap"),
            ("render", "5. Render", "9:16 crop, loudnorm, burn captions"),
        ]

        for stage_id, title, desc in stage_data:
            stage = PipelineStageWidget(stage_id, title, desc)
            self.stages[stage_id] = stage
            layout.addWidget(stage)

        # Progress bar
        self.overall_progress = QProgressBar()
        self.overall_progress.setRange(0, 100)
        self.overall_progress.setValue(0)
        self.overall_progress.setTextVisible(False)
        self.overall_progress.setFixedHeight(6)
        layout.addWidget(self.overall_progress)

        layout.addSpacing(16)

        # Settings panel
        self.settings_panel = SettingsPanel()
        self.settings_panel.settings_changed.connect(self._on_settings_changed)
        layout.addWidget(self.settings_panel)

        layout.addStretch()

        # Action buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setProperty("danger", "true")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel_pipeline)
        btn_layout.addWidget(self.cancel_btn)

        self.doctor_btn = QPushButton("Doctor")
        self.doctor_btn.setProperty("secondary", "true")
        self.doctor_btn.clicked.connect(self._run_doctor)
        btn_layout.addWidget(self.doctor_btn)

        layout.addLayout(btn_layout)

        return panel

    def _create_right_panel(self) -> QWidget:
        panel = QWidget()
        panel.setStyleSheet(f"background-color: {COLORS['bg_primary']};")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 24, 24, 24)
        layout.setSpacing(16)

        # Results header
        results_header = QHBoxLayout()
        results_header.setContentsMargins(0, 0, 0, 0)

        results_title = QLabel("RESULTS")
        results_title.setProperty("class", "caption")
        results_header.addWidget(results_title)

        results_header.addStretch()

        self.clip_count_label = QLabel("No clips yet")
        self.clip_count_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        results_header.addWidget(self.clip_count_label)

        layout.addLayout(results_header)

        # Results list (scrollable)
        from PySide6.QtWidgets import QScrollArea
        self.results_scroll = QScrollArea()
        self.results_scroll.setWidgetResizable(True)
        self.results_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.results_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        self.results_layout.setSpacing(12)
        self.results_layout.addStretch()

        self.results_scroll.setWidget(self.results_container)
        layout.addWidget(self.results_scroll, 1)

        # Logs section
        logs_label = QLabel("LOGS")
        logs_label.setProperty("class", "caption")
        layout.addWidget(logs_label)

        self.log_widget = LogWidget()
        self.log_widget.setMaximumHeight(200)
        layout.addWidget(self.log_widget)

        return panel

    def _on_url_submitted(self, url: str):
        """Handle URL submission."""
        if not url:
            return

        # Reset UI
        self._reset_pipeline_ui()
        self.url_input.set_processing(True)
        self.cancel_btn.setEnabled(True)
        self.statusBar().showMessage("Processing...")

        # Get settings
        settings = self.settings_panel.get_settings()
        self.current_settings = settings

        # Start worker
        self.worker = PipelineWorker(url, settings)
        self.worker.signals.log.connect(self._on_log)
        self.worker.signals.stage_update.connect(self._on_stage_update)
        self.worker.signals.clip_ready.connect(self._on_clip_ready)
        self.worker.signals.finished.connect(self._on_finished)
        self.worker.signals.error.connect(self._on_error)
        self.worker.start()

        # Start progress animation
        self._progress_value = 0
        self._progress_timer = QTimer()
        self._progress_timer.timeout.connect(self._animate_progress)
        self._progress_timer.start(100)

    def _reset_pipeline_ui(self):
        """Reset pipeline UI to initial state."""
        for stage in self.stages.values():
            stage.set_status("idle")
        self.overall_progress.setValue(0)
        self.clip_count_label.setText("No clips yet")
        self.output_clips.clear()

        # Clear results
        while self.results_layout.count() > 1:  # Keep the stretch
            item = self.results_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.log_widget.clear_logs()

    def _animate_progress(self):
        """Animate progress bar while processing."""
        if self._progress_value < 90:
            self._progress_value += 2
            self.overall_progress.setValue(self._progress_value)

    def _on_log(self, message: str, level: str):
        """Handle log message from worker."""
        self.log_widget.log(message, level)

    def _on_stage_update(self, stage_id: str, status: str):
        """Handle stage status update."""
        if stage_id in self.stages:
            self.stages[stage_id].set_status(status)

        # Update overall progress based on stage
        stage_order = ["ingest", "transcribe", "highlight", "timeline", "render"]
        if stage_id in stage_order:
            idx = stage_order.index(stage_id)
            if status == "complete":
                progress = int((idx + 1) / len(stage_order) * 100)
                self.overall_progress.setValue(progress)
            elif status == "running":
                progress = int(idx / len(stage_order) * 100)
                self.overall_progress.setValue(progress)

    def _on_clip_ready(self, clip_info: dict):
        """Handle completed clip."""
        clip_path = clip_info.get("path", "")
        if clip_path and Path(clip_path).exists():
            # Get clip info from summary.json if available
            summary_path = Path(clip_path).parent / "summary.json"
            title = Path(clip_path).stem
            duration = 0.0
            score = 0

            if summary_path.exists():
                try:
                    with open(summary_path) as f:
                        summary = json.load(f)
                        for clip in summary.get("clips", []):
                            if clip.get("path") == clip_path:
                                title = clip.get("title", title)
                                duration = clip.get("duration", duration)
                                score = clip.get("score", score)
                                break
                except Exception:
                    pass

            clip_widget = ClipResultWidget(
                index=len(self.output_clips) + 1,
                title=title,
                path=clip_path,
                duration=duration,
                score=score
            )
            clip_widget.open_requested.connect(self._open_file)
            clip_widget.folder_requested.connect(self._open_folder)

            # Insert before stretch
            self.results_layout.insertWidget(self.results_layout.count() - 1, clip_widget)
            self.output_clips.append(clip_path)

            self.clip_count_label.setText(f"{len(self.output_clips)} clip(s) generated")

    def _on_finished(self, result: dict):
        """Handle pipeline completion."""
        self._progress_timer.stop()
        self.overall_progress.setValue(100)
        self.url_input.set_processing(False)
        self.cancel_btn.setEnabled(False)

        if result.get("success"):
            self.statusBar().showMessage(f"Completed — {len(self.output_clips)} clip(s) generated")
            self.log_widget.log("All done! Clips are ready in the output folder.", "success")
        elif result.get("cancelled"):
            self.statusBar().showMessage("Cancelled")
            self.log_widget.log("Pipeline was cancelled", "warning")
        else:
            error = result.get("error", "Unknown error")
            self.statusBar().showMessage(f"Error: {error}")
            self.log_widget.log(f"Pipeline failed: {error}", "error")
            QMessageBox.critical(self, "Pipeline Error", f"The pipeline failed:\n\n{error}")

    def _on_error(self, error: str):
        """Handle error from worker."""
        self.log_widget.log(f"Error: {error}", "error")

    def _cancel_pipeline(self):
        """Cancel the running pipeline."""
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.log_widget.log("Cancelling pipeline...", "warning")
            self.cancel_btn.setEnabled(False)

    def _on_settings_changed(self, settings: dict):
        """Handle settings change."""
        self.current_settings = settings

    def _run_doctor(self):
        """Run agentclip doctor command."""
        self.log_widget.log("Running environment check...", "info")
        try:
            result = subprocess.run(
                [sys.executable, "-m", "agentclip.cli", "doctor"],
                capture_output=True,
                text=True,
                cwd="/home/dev_p/Projects/AgentClip"
            )
            for line in result.stdout.strip().split('\n'):
                self.log_widget.log(line, "info")
            if result.stderr:
                for line in result.stderr.strip().split('\n'):
                    self.log_widget.log(line, "error")
        except Exception as e:
            self.log_widget.log(f"Doctor check failed: {e}", "error")

    def _open_file(self, path: str):
        """Open a file with default application."""
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _open_folder(self, path: str):
        """Open folder in file manager."""
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))


def main(test_mode: bool = False):
    """Entry point for the GUI application."""
    app = QApplication(sys.argv)
    app.setApplicationName("AgentClip")
    app.setApplicationVersion("0.1.0")
    app.setOrganizationName("AgentClip")

    # Set application font
    font = QFont("Inter", 13)
    if not font.exactMatch():
        font = QFont("Segoe UI", 13)
    app.setFont(font)

    window = MainWindow()
    window.show()

    if test_mode:
        # Auto-exit after 1 second for headless testing
        QTimer.singleShot(1000, app.quit)

    return app.exec()


if __name__ == "__main__":
    test_mode = "--test" in sys.argv
    sys.exit(main(test_mode=test_mode))