"""Theme tokens, dynamic text scaling, and QSS for the native widget tree."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
FONT_FAMILY = "Manrope"
MONO_FAMILY = "IBM Plex Mono"
TEXT_SCALE = 1.0

DARK = dict(
    bg="#16191A",
    side="#141718",
    card="#242728",
    surface="#2D3133",
    hover="#33383B",
    text="#F2F4F3",
    muted="#A7B0AE",
    line="#3A3F42",
    track="#464C4F",
    bar="#F0F2F1",
    accent="#58B37C",
    accent_text="#9CE2B8",
    active="#2A4435",
    active_border="#4E8E68",
    warning="#E9B45F",
    warn_bg="#3C3126",
    cpu="#83C998",
    cpu_bg="#2B4033",
    ram="#C6B1EA",
    ram_bg="#393145",
    disk="#88BBE9",
    disk_bg="#293948",
    white="#14231A",
    focus="#7FD1A0",
    slider_track="#6B5A4D",
    slider_fill="#F0F2F1",
)

LIGHT = dict(
    bg="#F5F4F0",
    side="#ECEBE5",
    card="#FFFFFF",
    surface="#F1F0EB",
    hover="#E8E8E2",
    text="#222628",
    muted="#586166",
    line="#D9D9D1",
    track="#D8DDD9",
    bar="#262E2A",
    accent="#236E4E",
    accent_text="#1D5C41",
    active="#DCECE2",
    active_border="#2F7E5B",
    warning="#8B5A12",
    warn_bg="#F8ECD4",
    cpu="#236E4E",
    cpu_bg="#DCECE2",
    ram="#664A9E",
    ram_bg="#EEE7F8",
    disk="#265B8F",
    disk_bg="#E3EEF9",
    white="#FFFFFF",
    focus="#236E4E",
    slider_track="#C9C4BC",
    slider_fill="#236E4E",
)


def set_text_scale(percent: int):
    global TEXT_SCALE
    TEXT_SCALE = max(0.8, min(1.5, percent / 100.0))


def load_fonts(app):
    global FONT_FAMILY, MONO_FAMILY
    for name in ("Manrope.ttf", "IBMPlexMono-Regular.ttf", "IBMPlexMono-SemiBold.ttf"):
        font_path = FONTS / name
        if font_path.exists():
            QFontDatabase.addApplicationFont(str(font_path))
    families = QFontDatabase.families()
    if FONT_FAMILY not in families:
        FONT_FAMILY = app.font().family()
    if MONO_FAMILY not in families:
        MONO_FAMILY = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()
    app.setFont(text_font())


def text_font(size=14, weight=QFont.Weight.Normal, mono=False):
    font = QFont(MONO_FAMILY if mono else FONT_FAMILY)
    scaled = max(10, round(size * TEXT_SCALE))
    font.setPixelSize(scaled)
    font.setWeight(weight)
    if not mono and FONT_FAMILY == "Manrope":
        font.setVariableAxis(QFont.Tag("wght"), float(weight.value))
    return font


def resolve_theme(choice):
    if choice == "System":
        return LIGHT if QApplication.styleHints().colorScheme() == Qt.ColorScheme.Light else DARK
    return LIGHT if choice == "Light" else DARK


def widget_palette(t):
    palette = QPalette()
    for role, token in {
        "Window": "bg", "WindowText": "text", "Base": "card", "AlternateBase": "surface",
        "Text": "text", "Button": "surface", "ButtonText": "text", "Highlight": "accent",
        "HighlightedText": "white", "ToolTipBase": "surface", "ToolTipText": "text",
    }.items():
        palette.setColor(getattr(QPalette.ColorRole, role), QColor(t[token]))
    return palette


def stylesheet(t):
    return f"""
    QWidget {{ color: {t['text']}; }}
    QMainWindow, QWidget#shell, QWidget#pageBody {{ background: {t['bg']}; }}
    QFrame[panel="sidebar"] {{ background: {t['side']}; border-right: 1px solid {t['line']}; }}
    QFrame[panel="card"] {{ background: {t['card']}; border: 1px solid {t['line']}; border-radius: 12px; }}
    QFrame[panel="inner"] {{ background: {t['surface']}; border: 1px solid {t['line']}; border-radius: 10px; }}
    QFrame[panel="line"] {{ background: {t['line']}; min-height: 1px; max-height: 1px; border: none; }}
    QFrame[panel="selectable"] {{
        background: {t['card']}; border: 1px solid {t['line']}; border-radius: 10px;
    }}
    QFrame[panel="selectable"]:hover {{
        background: {t['hover']}; border-color: {t['active_border']};
    }}
    QFrame[panel="selectable"][selected="true"] {{
        background: {t['active']}; border: 2px solid {t['active_border']};
    }}
    QFrame[panel="hub"] {{
        background: {t['card']}; border: 1px solid {t['line']}; border-radius: 12px;
    }}
    QFrame[panel="hub"]:hover {{
        background: {t['hover']}; border-color: {t['active_border']};
    }}
    QLabel[tone="muted"] {{ color: {t['muted']}; }}
    QLabel[tone="accent"] {{ color: {t['accent_text']}; }}
    QLabel[tone="warning"] {{ color: {t['warning']}; }}
    QWidget[chip="cpu"], QWidget[chip="good"] {{ background: {t['cpu_bg']}; border-radius: 8px; }}
    QWidget[chip="ram"] {{ background: {t['ram_bg']}; border-radius: 8px; }}
    QWidget[chip="disk"] {{ background: {t['disk_bg']}; border-radius: 8px; }}
    QWidget[chip="warning"] {{ background: {t['warn_bg']}; border-radius: 8px; }}
    QWidget[chip="muted"] {{ background: {t['surface']}; border-radius: 8px; }}
    QPushButton, QComboBox, QSpinBox {{
        background: {t['card']}; border: 1px solid {t['line']}; border-radius: 8px;
        padding: 0px 14px; min-height: 40px; color: {t['text']};
    }}
    QPushButton:hover, QComboBox:hover, QSpinBox:hover {{ background: {t['hover']}; }}
    QPushButton:pressed {{ background: {t['track']}; }}
    QPushButton:focus, QComboBox:focus, QSpinBox:focus, QCheckBox:focus {{
        border: 1px solid {t['focus']};
    }}
    QPushButton[kind="primary"] {{
        background: {t['active']}; color: {t['text']}; border: 1px solid {t['active_border']};
    }}
    QPushButton[kind="primary"]:hover {{ background: {t['accent']}; color: {t['white']}; }}
    QPushButton[kind="ghost"] {{
        background: transparent; border: 1px solid transparent; color: {t['muted']}; padding: 0px 8px; min-height: 34px;
    }}
    QPushButton[kind="ghost"]:hover {{ background: {t['hover']}; color: {t['text']}; }}
    QPushButton[kind="preset"] {{
        background: {t['card']}; border: 1px solid {t['line']}; border-radius: 8px;
        padding: 6px 16px; min-height: 36px; color: {t['text']};
    }}
    QPushButton[kind="preset"]:hover {{ background: {t['hover']}; }}
    QPushButton[kind="preset"]:checked {{
        background: {t['surface']}; border: 1.5px solid {t['bar']}; color: {t['text']};
    }}
    QPushButton[kind="nav"] {{
        text-align: left; padding: 0px 14px; min-height: 44px;
        border: 1px solid transparent; border-radius: 10px;
        background: transparent; color: {t['muted']};
    }}
    QPushButton[kind="nav"]:hover {{ background: {t['hover']}; color: {t['text']}; }}
    QPushButton[kind="nav"]:checked {{
        background: {t['active']}; color: {t['text']}; border: 1px solid {t['active_border']};
    }}
    QPushButton[kind="nav"][compact="true"] {{ padding: 0px; text-align: center; }}
    QPushButton[kind="square"] {{ padding: 0px; }}
    QComboBox {{ padding-left: 11px; padding-right: 26px; }}
    QComboBox::drop-down {{ width: 24px; border: none; }}
    QComboBox::down-arrow {{ image: none; width: 0; height: 0; }}
    QComboBox QAbstractItemView {{
        background: {t['card']}; color: {t['text']};
        selection-background-color: {t['active']}; selection-color: {t['text']};
        border: 1px solid {t['line']}; outline: none;
    }}
    QCheckBox {{
        min-height: 38px; padding: 0 6px; spacing: 10px;
        border: 1px solid transparent; border-radius: 7px;
    }}
    QCheckBox::indicator {{ width: 18px; height: 18px; }}
    QSlider::groove:horizontal {{
        height: 8px;
        background: {t['slider_track']};
        border-radius: 4px;
    }}
    QSlider::sub-page:horizontal {{
        height: 8px;
        background: {t['slider_fill']};
        border-radius: 4px;
    }}
    QSlider::handle:horizontal {{
        background: {t['slider_fill']};
        border: 2px solid {t['card']};
        width: 18px;
        height: 18px;
        margin: -5px 0;
        border-radius: 9px;
    }}
    QSlider::handle:horizontal:hover {{
        border-color: {t['focus']};
    }}
    QScrollArea {{ background: transparent; border: 0; }}
    QScrollBar:vertical {{ background: {t['bg']}; width: 10px; margin: 2px 0; }}
    QScrollBar::handle:vertical {{ background: {t['track']}; border-radius: 5px; min-height: 28px; margin: 0 2px; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
    QToolTip {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['line']}; padding: 5px; }}
    """
