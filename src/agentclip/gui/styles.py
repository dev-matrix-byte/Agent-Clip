"""Professional dark theme stylesheet for AgentClip GUI."""

# Modern dark color palette
COLORS = {
    # Base backgrounds
    "bg_primary": "#1a1d21",        # Main window background
    "bg_secondary": "#21252b",      # Cards, panels
    "bg_tertiary": "#282c34",       # Input fields, buttons
    "bg_hover": "#323741",          # Hover states
    "bg_active": "#3a3f4b",         # Active/pressed states
    "bg_selected": "#2d4a6b",       # Selected items

    # Borders
    "border_subtle": "#3a3f4b",
    "border_default": "#4a4f5b",
    "border_focus": "#5a8fd4",

    # Text
    "text_primary": "#e6e8eb",       # Main text
    "text_secondary": "#9aa0a6",     # Secondary text
    "text_muted": "#6a6f78",         # Disabled/muted text
    "text_inverse": "#1a1d21",       # Text on accent backgrounds

    # Accent colors
    "accent_blue": "#4a9eff",        # Primary actions
    "accent_blue_hover": "#5aafff",
    "accent_blue_active": "#3a8eef",
    "accent_green": "#4ade80",       # Success/complete
    "accent_orange": "#fb923c",      # Warning/running
    "accent_red": "#f87171",         # Error
    "accent_purple": "#a855f7",      # AI/highlight

    # Status colors
    "status_idle": "#6a6f78",
    "status_running": "#fb923c",
    "status_complete": "#4ade80",
    "status_error": "#f87171",
    "status_pending": "#4a9eff",
}

# Component-specific styles
STYLESHEET = f"""
/* ===== Global ===== */
QWidget {{
    font-family: "Inter", "Segoe UI", "SF Pro Display", "Roboto", "Ubuntu", sans-serif;
    font-size: 13px;
    color: {COLORS["text_primary"]};
    background-color: {COLORS["bg_primary"]};
}}

QMainWindow {{
    background-color: {COLORS["bg_primary"]};
}}

/* ===== Scrollbars ===== */
QScrollBar:vertical {{
    background: {COLORS["bg_secondary"]};
    width: 8px;
    border: none;
    margin: 0px;
}}
QScrollBar::handle:vertical {{
    background: {COLORS["border_default"]};
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {COLORS["border_focus"]};
}}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {{
    background: none;
}}

QScrollBar:horizontal {{
    background: {COLORS["bg_secondary"]};
    height: 8px;
    border: none;
    margin: 0px;
}}
QScrollBar::handle:horizontal {{
    background: {COLORS["border_default"]};
    border-radius: 4px;
    min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {COLORS["border_focus"]};
}}

/* ===== Buttons ===== */
QPushButton {{
    background-color: {COLORS["bg_tertiary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 500;
    color: {COLORS["text_primary"]};
    min-height: 20px;
}}
QPushButton:hover {{
    background-color: {COLORS["bg_hover"]};
    border-color: {COLORS["border_focus"]};
}}
QPushButton:pressed {{
    background-color: {COLORS["bg_active"]};
}}
QPushButton:disabled {{
    background-color: {COLORS["bg_secondary"]};
    border-color: {COLORS["border_subtle"]};
    color: {COLORS["text_muted"]};
}}

/* Primary action button */
QPushButton[primary="true"] {{
    background-color: {COLORS["accent_blue"]};
    border-color: {COLORS["accent_blue"]};
    color: {COLORS["text_inverse"]};
    font-weight: 600;
}}
QPushButton[primary="true"]:hover {{
    background-color: {COLORS["accent_blue_hover"]};
    border-color: {COLORS["accent_blue_hover"]};
}}
QPushButton[primary="true"]:pressed {{
    background-color: {COLORS["accent_blue_active"]};
    border-color: {COLORS["accent_blue_active"]};
}}
QPushButton[primary="true"]:disabled {{
    background-color: {COLORS["bg_secondary"]};
    border-color: {COLORS["border_subtle"]};
    color: {COLORS["text_muted"]};
}}

/* Secondary action button */
QPushButton[secondary="true"] {{
    background-color: transparent;
    border-color: {COLORS["border_default"]};
    color: {COLORS["text_primary"]};
}}
QPushButton[secondary="true"]:hover {{
    background-color: {COLORS["bg_hover"]};
    border-color: {COLORS["border_focus"]};
}}

/* Danger button */
QPushButton[danger="true"] {{
    background-color: {COLORS["accent_red"]};
    border-color: {COLORS["accent_red"]};
    color: {COLORS["text_inverse"]};
    font-weight: 600;
}}
QPushButton[danger="true"]:hover {{
    background-color: #ef4444;
    border-color: #ef4444;
}}

/* ===== Line Edits ===== */
QLineEdit {{
    background-color: {COLORS["bg_tertiary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 6px;
    padding: 10px 12px;
    color: {COLORS["text_primary"]};
    selection-background-color: {COLORS["accent_blue"]};
}}
QLineEdit:hover {{
    border-color: {COLORS["border_focus"]};
}}
QLineEdit:focus {{
    border-color: {COLORS["accent_blue"]};
    background-color: {COLORS["bg_secondary"]};
}}
QLineEdit:disabled {{
    background-color: {COLORS["bg_secondary"]};
    border-color: {COLORS["border_subtle"]};
    color: {COLORS["text_muted"]};
}}

/* ===== Text Edit / Plain Text Edit ===== */
QTextEdit, QPlainTextEdit {{
    background-color: {COLORS["bg_tertiary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 6px;
    padding: 8px;
    color: {COLORS["text_primary"]};
    selection-background-color: {COLORS["accent_blue"]};
    font-family: "JetBrains Mono", "Fira Code", "Consolas", monospace;
    font-size: 12px;
}}
QTextEdit:hover, QPlainTextEdit:hover {{
    border-color: {COLORS["border_focus"]};
}}
QTextEdit:focus, QPlainTextEdit:focus {{
    border-color: {COLORS["accent_blue"]};
}}

/* ===== ComboBox ===== */
QComboBox {{
    background-color: {COLORS["bg_tertiary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 6px;
    padding: 8px 12px;
    color: {COLORS["text_primary"]};
    min-height: 20px;
}}
QComboBox:hover {{
    border-color: {COLORS["border_focus"]};
}}
QComboBox:focus {{
    border-color: {COLORS["accent_blue"]};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {COLORS["text_secondary"]};
    margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background-color: {COLORS["bg_secondary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 6px;
    padding: 4px;
    selection-background-color: {COLORS["accent_blue"]};
    outline: none;
}}
QComboBox QAbstractItemView::item {{
    padding: 8px 12px;
    border-radius: 4px;
}}
QComboBox QAbstractItemView::item:hover {{
    background-color: {COLORS["bg_hover"]};
}}

/* ===== CheckBox ===== */
QCheckBox {{
    color: {COLORS["text_primary"]};
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 1px solid {COLORS["border_default"]};
    border-radius: 4px;
    background-color: {COLORS["bg_tertiary"]};
}}
QCheckBox::indicator:hover {{
    border-color: {COLORS["border_focus"]};
}}
QCheckBox::indicator:checked {{
    background-color: {COLORS["accent_blue"]};
    border-color: {COLORS["accent_blue"]};
    image: url(data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIiIGhlaWdodD0iOSIgdmlld0JveD0iMCAwIDEyIDkiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxwYXRoIGQ9Ik0xIDQuNUw0LjUgOEwxMSAxIiBzdHJva2U9IndoaXRlIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPgo8L3N2Zz4=);
}}
QCheckBox::indicator:disabled {{
    background-color: {COLORS["bg_secondary"]};
    border-color: {COLORS["border_subtle"]};
}}

/* ===== RadioButton ===== */
QRadioButton {{
    color: {COLORS["text_primary"]};
    spacing: 8px;
}}
QRadioButton::indicator {{
    width: 18px;
    height: 18px;
    border: 1px solid {COLORS["border_default"]};
    border-radius: 9px;
    background-color: {COLORS["bg_tertiary"]};
}}
QRadioButton::indicator:hover {{
    border-color: {COLORS["border_focus"]};
}}
QRadioButton::indicator:checked {{
    background-color: {COLORS["bg_tertiary"]};
    border-color: {COLORS["accent_blue"]};
}}
QRadioButton::indicator:checked::before {{
    content: "";
    display: block;
    width: 8px;
    height: 8px;
    border-radius: 4px;
    background-color: {COLORS["accent_blue"]};
    margin: 4px;
}}

/* ===== SpinBox / DoubleSpinBox ===== */
QSpinBox, QDoubleSpinBox {{
    background-color: {COLORS["bg_tertiary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 6px;
    padding: 8px 12px;
    color: {COLORS["text_primary"]};
    min-height: 20px;
}}
QSpinBox:hover, QDoubleSpinBox:hover {{
    border-color: {COLORS["border_focus"]};
}}
QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {COLORS["accent_blue"]};
}}
QSpinBox::up-button, QDoubleSpinBox::up-button {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 24px;
    border-left: 1px solid {COLORS["border_default"]};
    border-top-right-radius: 6px;
    background-color: transparent;
}}
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 24px;
    border-left: 1px solid {COLORS["border_default"]};
    border-bottom-right-radius: 6px;
    background-color: transparent;
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    image: url(data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIiIGhlaWdodD0iNiIgdmlld0JveD0iMCAwIDEyIDYiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxwYXRoIGQ9Ik0xIDVMNiAxTTEgNUw2IDEiIHN0cm9rZT0iIzk5YTFhYiIgc3Ryb2tlLXdpZHRoPSIxLjUiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPgo8L3N2Zz4=);
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    image: url(data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIiIGhlaWdodD0iNiIgdmlld0JveD0iMCAwIDEyIDYiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxwYXRoIGQ9Ik0xIDFMNiA1TTEgMUw2IDUiIHN0cm9rZT0iIzk5YTFhYiIgc3Ryb2tlLXdpZHRoPSIxLjUiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPgo8L3N2Zz4=);
}}

/* ===== ProgressBar ===== */
QProgressBar {{
    background-color: {COLORS["bg_tertiary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 6px;
    text-align: center;
    color: {COLORS["text_primary"]};
    font-weight: 500;
    height: 24px;
}}
QProgressBar::chunk {{
    background-color: {COLORS["accent_blue"]};
    border-radius: 5px;
    margin: 1px;
}}

/* ===== GroupBox ===== */
QGroupBox {{
    background-color: {COLORS["bg_secondary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 8px;
    margin-top: 16px;
    padding-top: 16px;
    font-weight: 600;
    color: {COLORS["text_primary"]};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    top: -2px;
    padding: 0 8px;
    color: {COLORS["text_secondary"]};
    font-size: 12px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}

/* ===== TabWidget ===== */
QTabWidget::pane {{
    border: 1px solid {COLORS["border_default"]};
    border-radius: 6px;
    background-color: {COLORS["bg_secondary"]};
    margin-top: -1px;
}}
QTabBar::tab {{
    background-color: {COLORS["bg_tertiary"]};
    border: 1px solid {COLORS["border_default"]};
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 10px 20px;
    margin-right: 2px;
    color: {COLORS["text_secondary"]};
    font-weight: 500;
}}
QTabBar::tab:selected {{
    background-color: {COLORS["bg_secondary"]};
    border-color: {COLORS["border_default"]};
    color: {COLORS["text_primary"]};
}}
QTabBar::tab:hover:!selected {{
    background-color: {COLORS["bg_hover"]};
    color: {COLORS["text_primary"]};
}}

/* ===== ListWidget / TreeWidget ===== */
QListWidget, QTreeWidget {{
    background-color: {COLORS["bg_secondary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 6px;
    padding: 4px;
    outline: none;
}}
QListWidget::item, QTreeWidget::item {{
    padding: 10px 12px;
    border-radius: 4px;
    color: {COLORS["text_primary"]};
}}
QListWidget::item:hover, QTreeWidget::item:hover {{
    background-color: {COLORS["bg_hover"]};
}}
QListWidget::item:selected, QTreeWidget::item:selected {{
    background-color: {COLORS["bg_selected"]};
    color: {COLORS["text_primary"]};
}}

/* ===== Header ===== */
QHeaderView::section {{
    background-color: {COLORS["bg_tertiary"]};
    border: none;
    border-bottom: 1px solid {COLORS["border_default"]};
    border-right: 1px solid {COLORS["border_default"]};
    padding: 10px 12px;
    font-weight: 600;
    color: {COLORS["text_secondary"]};
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}
QHeaderView::section:last {{
    border-right: none;
}}

/* ===== ToolTip ===== */
QToolTip {{
    background-color: {COLORS["bg_tertiary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 6px;
    padding: 8px 12px;
    color: {COLORS["text_primary"]};
    font-size: 12px;
}}

/* ===== Separator ===== */
QFrame[frameShape="4"], QFrame[frameShape="5"] {{
    color: {COLORS["border_default"]};
}}

/* ===== Slider ===== */
QSlider::groove:horizontal {{
    height: 4px;
    background: {COLORS["bg_tertiary"]};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    width: 16px;
    height: 16px;
    border-radius: 8px;
    background: {COLORS["accent_blue"]};
    margin: -6px 0;
}}
QSlider::handle:horizontal:hover {{
    background: {COLORS["accent_blue_hover"]};
}}
QSlider::sub-page:horizontal {{
    background: {COLORS["accent_blue"]};
    border-radius: 2px;
}}

/* ===== Label ===== */
QLabel {{
    color: {COLORS["text_primary"]};
}}
QLabel[class="heading"] {{
    font-size: 24px;
    font-weight: 700;
    color: {COLORS["text_primary"]};
}}
QLabel[class="subheading"] {{
    font-size: 14px;
    font-weight: 500;
    color: {COLORS["text_secondary"]};
}}
QLabel[class="caption"] {{
    font-size: 11px;
    color: {COLORS["text_muted"]};
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}
QLabel[class="status"] {{
    font-size: 12px;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 12px;
}}

/* ===== Custom Status Labels ===== */
QLabel[status="idle"] {{
    background-color: {COLORS["bg_tertiary"]};
    color: {COLORS["text_muted"]};
}}
QLabel[status="running"] {{
    background-color: rgba(251, 146, 60, 0.15);
    color: {COLORS["accent_orange"]};
}}
QLabel[status="complete"] {{
    background-color: rgba(74, 222, 128, 0.15);
    color: {COLORS["accent_green"]};
}}
QLabel[status="error"] {{
    background-color: rgba(248, 113, 113, 0.15);
    color: {COLORS["accent_red"]};
}}
QLabel[status="pending"] {{
    background-color: rgba(74, 158, 255, 0.15);
    color: {COLORS["accent_blue"]};
}}

/* ===== Card Widget ===== */
QFrame[class="card"] {{
    background-color: {COLORS["bg_secondary"]};
    border: 1px solid {COLORS["border_default"]};
    border-radius: 8px;
}}
QFrame[class="card"]:hover {{
    border-color: {COLORS["border_focus"]};
}}
"""

def apply_stylesheet(app):
    """Apply the dark theme stylesheet to the application."""
    app.setStyleSheet(STYLESHEET)


def get_color(name):
    """Get a color from the palette."""
    return COLORS.get(name, "#000000")