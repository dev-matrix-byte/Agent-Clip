"""Custom widgets for AgentClip GUI."""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import Qt, QSize, Signal, QPropertyAnimation, QEasingCurve, QRect, QTimer
from PySide6.QtGui import QIcon, QPixmap, QFont, QPainter, QColor, QBrush, QPen, QLinearGradient
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QFrame, QProgressBar, QSizePolicy, QSpacerItem, QGraphicsDropShadowEffect,
    QTextEdit, QPlainTextEdit, QFileDialog, QMessageBox, QToolTip,
    QGroupBox, QRadioButton, QDoubleSpinBox, QSpinBox, QComboBox, QCheckBox, QScrollArea
)

from .styles import COLORS, get_color


class CardWidget(QFrame):
    """A card-style container with subtle shadow and hover effect."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setProperty("class", "card")
        self.setFrameShape(QFrame.Shape.StyledPanel)

        # Add subtle drop shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 40))
        self.setGraphicsEffect(shadow)

        self._hovered = False

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._hovered:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(QColor(get_color("border_focus")), 1)
            painter.setPen(pen)
            painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 8, 8)


class PipelineStageWidget(QWidget):
    """Visual representation of a pipeline stage with status."""

    def __init__(self, stage_id: str, title: str, description: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.stage_id = stage_id
        self.title = title
        self.description = description
        self._status = "idle"  # idle, pending, running, complete, error
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(12)

        # Status indicator circle
        self.indicator = QLabel()
        self.indicator.setFixedSize(28, 28)
        self.indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.indicator.setStyleSheet(f"""
            QLabel {{
                background-color: {COLORS['bg_tertiary']};
                border: 2px solid {COLORS['border_default']};
                border-radius: 14px;
                color: {COLORS['text_muted']};
                font-size: 12px;
                font-weight: 600;
            }}
        """)
        self.indicator.setText("1")  # Will be updated

        # Info
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)

        self.title_label = QLabel(self.title)
        self.title_label.setStyleSheet("font-weight: 600; font-size: 13px;")
        info_layout.addWidget(self.title_label)

        self.desc_label = QLabel(self.description)
        self.desc_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        info_layout.addWidget(self.desc_label)

        layout.addWidget(self.indicator)
        layout.addLayout(info_layout)
        layout.addStretch()

        # Status badge
        self.status_badge = QLabel("IDLE")
        self.status_badge.setProperty("status", "idle")
        self.status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_badge.setFixedWidth(80)
        self.status_badge.setStyleSheet("""
            QLabel[status="idle"] {
                background-color: #2d3139;
                color: #6a6f78;
                border-radius: 10px;
                padding: 4px 8px;
                font-size: 10px;
                font-weight: 600;
            }
            QLabel[status="pending"] {
                background-color: rgba(74, 158, 255, 0.15);
                color: #4a9eff;
                border-radius: 10px;
                padding: 4px 8px;
                font-size: 10px;
                font-weight: 600;
            }
            QLabel[status="running"] {
                background-color: rgba(251, 146, 60, 0.15);
                color: #fb923c;
                border-radius: 10px;
                padding: 4px 8px;
                font-size: 10px;
                font-weight: 600;
            }
            QLabel[status="complete"] {
                background-color: rgba(74, 222, 128, 0.15);
                color: #4ade80;
                border-radius: 10px;
                padding: 4px 8px;
                font-size: 10px;
                font-weight: 600;
            }
            QLabel[status="error"] {
                background-color: rgba(248, 113, 113, 0.15);
                color: #f87171;
                border-radius: 10px;
                padding: 4px 8px;
                font-size: 10px;
                font-weight: 600;
            }
        """)
        layout.addWidget(self.status_badge)

        self.set_status("idle")

    def set_status(self, status: str):
        """Set the stage status: idle, pending, running, complete, error"""
        self._status = status

        status_config = {
            "idle": {"text": "IDLE", "indicator_bg": COLORS["bg_tertiary"], "indicator_border": COLORS["border_default"], "indicator_text": COLORS["text_muted"], "number": "⏸"},
            "pending": {"text": "QUEUED", "indicator_bg": COLORS["accent_blue"], "indicator_border": COLORS["accent_blue"], "indicator_text": COLORS["text_inverse"], "number": "⏳"},
            "running": {"text": "RUNNING", "indicator_bg": COLORS["accent_orange"], "indicator_border": COLORS["accent_orange"], "indicator_text": COLORS["text_inverse"], "number": "⟳"},
            "complete": {"text": "DONE", "indicator_bg": COLORS["accent_green"], "indicator_border": COLORS["accent_green"], "indicator_text": COLORS["text_inverse"], "number": "✓"},
            "error": {"text": "ERROR", "indicator_bg": COLORS["accent_red"], "indicator_border": COLORS["accent_red"], "indicator_text": COLORS["text_inverse"], "number": "✕"},
        }

        cfg = status_config.get(status, status_config["idle"])

        self.status_badge.setText(cfg["text"])
        self.status_badge.setProperty("status", status)
        self.status_badge.style().unpolish(self.status_badge)
        self.status_badge.style().polish(self.status_badge)

        self.indicator.setText(cfg["number"])
        self.indicator.setStyleSheet(f"""
            QLabel {{
                background-color: {cfg['indicator_bg']};
                border: 2px solid {cfg['indicator_border']};
                border-radius: 14px;
                color: {cfg['indicator_text']};
                font-size: 12px;
                font-weight: 600;
            }}
        """)


class ClipResultWidget(QFrame):
    """Widget displaying a rendered clip result."""

    open_requested = Signal(str)  # path
    folder_requested = Signal(str)  # directory

    def __init__(self, index: int, title: str, path: str, duration: float, score: int, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.clip_path = path
        self.setProperty("class", "card")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedHeight(90)
        self._setup_ui(index, title, path, duration, score)

    def _setup_ui(self, index: int, title: str, path: str, duration: float, score: int):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(16)

        # Index badge
        index_label = QLabel(f"{index:02d}")
        index_label.setFixedSize(40, 40)
        index_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        index_label.setStyleSheet(f"""
            QLabel {{
                background-color: {COLORS['accent_blue']};
                color: {COLORS['text_inverse']};
                border-radius: 20px;
                font-weight: 700;
                font-size: 14px;
            }}
        """)
        layout.addWidget(index_label)

        # Info
        info_layout = QVBoxLayout()
        info_layout.setSpacing(4)

        title_label = QLabel(title)
        title_label.setStyleSheet("font-weight: 600; font-size: 13px;")
        title_label.setWordWrap(True)
        info_layout.addWidget(title_label)

        meta_layout = QHBoxLayout()
        meta_layout.setSpacing(16)

        duration_label = QLabel(f"⏱ {duration:.1f}s")
        duration_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 11px;")
        meta_layout.addWidget(duration_label)

        score_label = QLabel(f"★ {score}/100")
        score_label.setStyleSheet(f"color: {COLORS['accent_orange']}; font-weight: 600; font-size: 11px;")
        meta_layout.addWidget(score_label)

        path_label = QLabel(str(Path(path).parent.name))
        path_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        meta_layout.addWidget(path_label)

        meta_layout.addStretch()
        info_layout.addLayout(meta_layout)
        layout.addLayout(info_layout, 1)

        # Actions
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(8)

        open_btn = QPushButton("Open")
        open_btn.setProperty("secondary", "true")
        open_btn.setFixedWidth(70)
        open_btn.clicked.connect(lambda: self.open_requested.emit(self.clip_path))
        actions_layout.addWidget(open_btn)

        folder_btn = QPushButton("Folder")
        folder_btn.setProperty("secondary", "true")
        folder_btn.setFixedWidth(70)
        folder_btn.clicked.connect(lambda: self.folder_requested.emit(str(Path(self.clip_path).parent)))
        actions_layout.addWidget(folder_btn)

        layout.addLayout(actions_layout)


class UrlInputWidget(QWidget):
    """URL input with validation and paste detection."""

    url_submitted = Signal(str)
    paste_detected = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Input row
        input_layout = QHBoxLayout()
        input_layout.setSpacing(10)

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Paste YouTube URL or drag a local MP4 file here...")
        self.url_input.setMinimumHeight(48)
        self.url_input.setFont(QFont("Inter", 13))
        self.url_input.returnPressed.connect(self._on_submit)
        input_layout.addWidget(self.url_input, 1)

        self.submit_btn = QPushButton("Process")
        self.submit_btn.setProperty("primary", "true")
        self.submit_btn.setFixedHeight(48)
        self.submit_btn.setMinimumWidth(130)
        self.submit_btn.setFont(QFont("Inter", 13, QFont.Weight.DemiBold))
        self.submit_btn.clicked.connect(self._on_submit)
        input_layout.addWidget(self.submit_btn)

        layout.addLayout(input_layout)

        # Hint
        self.hint_label = QLabel("Supports: youtube.com, youtu.be, youtube.com/shorts, or local .mp4 files")
        self.hint_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        layout.addWidget(self.hint_label)

        # Enable drag and drop
        self.setAcceptDrops(True)

    def _on_submit(self):
        url = self.url_input.text().strip()
        if url:
            self.url_submitted.emit(url)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()
            self.url_input.setStyleSheet(f"""
                QLineEdit {{
                    border-color: {COLORS['accent_blue']};
                    background-color: {COLORS['bg_secondary']};
                }}
            """)

    def dragLeaveEvent(self, event):
        self.url_input.setStyleSheet("")

    def dropEvent(self, event):
        self.url_input.setStyleSheet("")
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                path = url.toLocalFile()
                if path.endswith(('.mp4', '.mov', '.mkv', '.webm', '.avi')):
                    self.url_input.setText(path)
                    self._on_submit()
                    break
        elif event.mimeData().hasText():
            text = event.mimeData().text().strip()
            self.url_input.setText(text)
            self._on_submit()

    def set_processing(self, processing: bool):
        self.url_input.setEnabled(not processing)
        self.submit_btn.setEnabled(not processing)
        if processing:
            self.submit_btn.setText("Processing...")
        else:
            self.submit_btn.setText("Process")

    def get_url(self) -> str:
        return self.url_input.text().strip()

    def clear(self):
        self.url_input.clear()


class SettingsPanel(QWidget):
    """Collapsible settings panel."""

    settings_changed = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._expanded = False
        self._setup_ui()

    def _setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # Toggle header
        self.toggle_btn = QPushButton("⚙  Settings  ▼")
        self.toggle_btn.setProperty("secondary", "true")
        self.toggle_btn.setStyleSheet(f"""
            QPushButton[secondary="true"] {{
                text-align: left;
                padding: 12px 16px;
                font-weight: 600;
                font-size: 13px;
                border-radius: 8px;
                background-color: {COLORS['bg_tertiary']};
                border-color: {COLORS['border_default']};
            }}
            QPushButton[secondary="true"]:hover {{
                background-color: {COLORS['bg_hover']};
                border-color: {COLORS['border_focus']};
            }}
        """)
        self.toggle_btn.clicked.connect(self._toggle)
        self.main_layout.addWidget(self.toggle_btn)

        # Content widget (hidden by default)
        self.content = QWidget()
        self.content.setVisible(False)
        self.content.setMaximumHeight(0)
        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(16, 12, 16, 16)
        content_layout.setSpacing(16)

        # Framing mode
        framing_group = QGroupBox("Video Framing")
        framing_layout = QVBoxLayout(framing_group)
        framing_layout.setSpacing(8)

        self.framing_center = QRadioButton("Center Crop (Fast)")
        self.framing_center.setChecked(True)
        self.framing_center.toggled.connect(self._emit_settings)
        framing_layout.addWidget(self.framing_center)

        self.framing_blur = QRadioButton("Blurred Background")
        self.framing_blur.toggled.connect(self._emit_settings)
        framing_layout.addWidget(self.framing_blur)

        content_layout.addWidget(framing_group)

        # Clip duration
        duration_group = QGroupBox("Clip Duration")
        duration_layout = QVBoxLayout(duration_group)
        duration_layout.setSpacing(8)

        min_layout = QHBoxLayout()
        min_layout.addWidget(QLabel("Min:"))
        self.min_duration = QDoubleSpinBox()
        self.min_duration.setRange(5, 120)
        self.min_duration.setValue(15)
        self.min_duration.setSuffix(" s")
        self.min_duration.valueChanged.connect(self._emit_settings)
        min_layout.addWidget(self.min_duration)
        min_layout.addStretch()
        duration_layout.addLayout(min_layout)

        max_layout = QHBoxLayout()
        max_layout.addWidget(QLabel("Max:"))
        self.max_duration = QDoubleSpinBox()
        self.max_duration.setRange(10, 300)
        self.max_duration.setValue(75)
        self.max_duration.setSuffix(" s")
        self.max_duration.valueChanged.connect(self._emit_settings)
        max_layout.addWidget(self.max_duration)
        max_layout.addStretch()
        duration_layout.addLayout(max_layout)

        target_layout = QHBoxLayout()
        target_layout.addWidget(QLabel("Target:"))
        self.target_min = QDoubleSpinBox()
        self.target_min.setRange(10, 180)
        self.target_min.setValue(20)
        self.target_min.setSuffix(" s")
        self.target_min.valueChanged.connect(self._emit_settings)
        target_layout.addWidget(self.target_min)

        target_layout.addWidget(QLabel("–"))
        self.target_max = QDoubleSpinBox()
        self.target_max.setRange(10, 180)
        self.target_max.setValue(60)
        self.target_max.setSuffix(" s")
        self.target_max.valueChanged.connect(self._emit_settings)
        target_layout.addWidget(self.target_max)
        target_layout.addStretch()
        duration_layout.addLayout(target_layout)

        # Max clips
        max_clips_layout = QHBoxLayout()
        max_clips_layout.addWidget(QLabel("Max Clips:"))
        self.max_clips = QSpinBox()
        self.max_clips.setRange(1, 20)
        self.max_clips.setValue(5)
        self.max_clips.valueChanged.connect(self._emit_settings)
        max_clips_layout.addWidget(self.max_clips)
        max_clips_layout.addStretch()
        duration_layout.addLayout(max_clips_layout)

        content_layout.addWidget(duration_group)

        # Output options
        output_group = QGroupBox("Output Options")
        output_layout = QVBoxLayout(output_group)
        output_layout.setSpacing(8)

        self.loudnorm_check = QCheckBox("Apply Loudness Normalization (EBU R128)")
        self.loudnorm_check.setChecked(True)
        self.loudnorm_check.toggled.connect(self._emit_settings)
        output_layout.addWidget(self.loudnorm_check)

        self.burn_captions_check = QCheckBox("Burn Captions into Video")
        self.burn_captions_check.setChecked(True)
        self.burn_captions_check.toggled.connect(self._emit_settings)
        output_layout.addWidget(self.burn_captions_check)

        content_layout.addWidget(output_group)

        # Advanced
        advanced_group = QGroupBox("Advanced")
        advanced_layout = QVBoxLayout(advanced_group)
        advanced_layout.setSpacing(8)

        whisper_layout = QHBoxLayout()
        whisper_layout.addWidget(QLabel("Whisper Model:"))
        self.whisper_model = QComboBox()
        self.whisper_model.addItems(["tiny.en", "base.en", "small.en", "medium.en"])
        self.whisper_model.setCurrentText("base.en")
        self.whisper_model.currentTextChanged.connect(self._emit_settings)
        whisper_layout.addWidget(self.whisper_model)
        whisper_layout.addStretch()
        advanced_layout.addLayout(whisper_layout)

        ollama_layout = QHBoxLayout()
        ollama_layout.addWidget(QLabel("Ollama Model:"))
        self.ollama_model = QComboBox()
        self.ollama_model.addItems(["qwen2.5:3b", "llama3.2:3b", "gemma3:4b", "phi3:3.8b"])
        self.ollama_model.setCurrentText("qwen2.5:3b")
        self.ollama_model.currentTextChanged.connect(self._emit_settings)
        ollama_layout.addWidget(self.ollama_model)
        ollama_layout.addStretch()
        advanced_layout.addLayout(ollama_layout)

        content_layout.addWidget(advanced_group)

        content_layout.addStretch()
        self.main_layout.addWidget(self.content)

    def _toggle(self):
        self._expanded = not self._expanded
        self.content.setVisible(self._expanded)
        self.toggle_btn.setText(f"⚙  Settings  {'▲' if self._expanded else '▼'}")

        # Animate
        self.anim = QPropertyAnimation(self.content, b"maximumHeight")
        self.anim.setDuration(250)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        if self._expanded:
            self.anim.setStartValue(0)
            self.anim.setEndValue(500)
        else:
            self.anim.setStartValue(self.content.height())
            self.anim.setEndValue(0)
        self.anim.start()

    def _emit_settings(self):
        settings = {
            "framing_mode": "center" if self.framing_center.isChecked() else "blurred_bg",
            "min_clip_seconds": self.min_duration.value(),
            "max_clip_seconds": self.max_duration.value(),
            "target_min_seconds": self.target_min.value(),
            "target_max_seconds": self.target_max.value(),
            "max_clips": self.max_clips.value(),
            "apply_loudnorm": self.loudnorm_check.isChecked(),
            "burn_captions": self.burn_captions_check.isChecked(),
            "whisper_model": self.whisper_model.currentText(),
            "ollama_model": self.ollama_model.currentText(),
        }
        self.settings_changed.emit(settings)

    def get_settings(self) -> dict:
        return {
            "framing_mode": "center" if self.framing_center.isChecked() else "blurred_bg",
            "min_clip_seconds": self.min_duration.value(),
            "max_clip_seconds": self.max_duration.value(),
            "target_min_seconds": self.target_min.value(),
            "target_max_seconds": self.target_max.value(),
            "max_clips": self.max_clips.value(),
            "apply_loudnorm": self.loudnorm_check.isChecked(),
            "burn_captions": self.burn_captions_check.isChecked(),
            "whisper_model": self.whisper_model.currentText(),
            "ollama_model": self.ollama_model.currentText(),
        }


class LogWidget(QPlainTextEdit):
    """Styled log output widget."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumBlockCount(500)
        self.setFont(QFont("JetBrains Mono", 11))
        self.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {COLORS['bg_tertiary']};
                border: 1px solid {COLORS['border_default']};
                border-radius: 6px;
                padding: 10px;
                color: {COLORS['text_primary']};
                selection-background-color: {COLORS['accent_blue']};
                font-family: "JetBrains Mono", "Fira Code", "Consolas", monospace;
                font-size: 11px;
                line-height: 1.5;
            }}
        """)

    def log(self, message: str, level: str = "info"):
        """Add a log message with color coding."""
        colors = {
            "info": COLORS["text_primary"],
            "success": COLORS["accent_green"],
            "warning": COLORS["accent_orange"],
            "error": COLORS["accent_red"],
            "debug": COLORS["text_muted"],
            "stage": COLORS["accent_blue"],
        }
        color = colors.get(level, COLORS["text_primary"])
        self.appendHtml(f'<span style="color: {color};">{message}</span>')
        self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())

    def clear_logs(self):
        self.clear()