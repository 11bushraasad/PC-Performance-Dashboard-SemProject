"""Theme tokens and QSS for the complete native widget tree."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
FONT_FAMILY = "Manrope"
MONO_FAMILY = "IBM Plex Mono"

DARK = dict(
    bg="#15171C", side="#1B1E25", card="#20242D", surface="#292E39", hover="#303645",
    text="#F1F2F5", muted="#A9B1C0", line="#363C49", track="#3A414E",
    accent="#A7D8C8", active="#263A38", warning="#E9B45F", warn_bg="#3C3126",
    cpu="#A7D8C8", ram="#C6B6F2", disk="#A7CEF6", disk_bg="#2A384A", ram_bg="#363047",
    white="#152620", focus="#BCE7DA",
)
LIGHT = dict(
    bg="#F4F3EF", side="#EBEAE5", card="#FFFFFF", surface="#F0F0EC", hover="#E7E8E3",
    text="#252A30", muted="#555E69", line="#D8D8D0", track="#DCE0DC",
    accent="#1E6957", active="#DDEDE5", warning="#825313", warn_bg="#FAEDD7",
    cpu="#1E6957", ram="#654B9E", disk="#285C91", disk_bg="#E4EFFC", ram_bg="#EEE8F9",
    white="#FFFFFF", focus="#1E6957",
)


def load_fonts(app):
    global FONT_FAMILY, MONO_FAMILY
    for name in ("Manrope.ttf", "IBMPlexMono-Regular.ttf", "IBMPlexMono-SemiBold.ttf"):
        QFontDatabase.addApplicationFont(str(FONTS / name))
    families = QFontDatabase.families()
    if FONT_FAMILY not in families:
        FONT_FAMILY = app.font().family()
    if MONO_FAMILY not in families:
        MONO_FAMILY = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()
    app.setFont(text_font())


def text_font(size=14, weight=QFont.Weight.Normal, mono=False):
    font = QFont(MONO_FAMILY if mono else FONT_FAMILY)
    font.setPixelSize(size)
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
    QFrame[panel="top"] {{ background: {t['bg']}; border-bottom: 1px solid {t['line']}; }}
    QFrame[panel="card"] {{ background: {t['card']}; border: 1px solid {t['line']}; border-radius: 12px; }}
    QFrame[panel="inner"] {{ background: {t['surface']}; border: 1px solid {t['line']}; border-radius: 9px; }}
    QFrame[panel="line"] {{ background: {t['line']}; min-height: 1px; max-height: 1px; }}
    QLabel[tone="muted"] {{ color: {t['muted']}; }}
    QLabel[tone="accent"] {{ color: {t['accent']}; }}
    QLabel[tone="warning"] {{ color: {t['warning']}; }}
    QWidget[chip="cpu"], QWidget[chip="good"] {{ background: {t['active']}; border-radius: 8px; }}
    QWidget[chip="ram"] {{ background: {t['ram_bg']}; border-radius: 8px; }}
    QWidget[chip="disk"] {{ background: {t['disk_bg']}; border-radius: 8px; }}
    QWidget[chip="warning"] {{ background: {t['warn_bg']}; border-radius: 8px; }}
    QWidget[chip="muted"] {{ background: {t['surface']}; border-radius: 8px; }}
    QPushButton, QComboBox, QSpinBox {{
        background: {t['card']}; border: 1px solid {t['line']}; border-radius: 7px;
        padding: 0px 12px; min-height: 42px; color: {t['text']};
    }}
    QPushButton:hover, QComboBox:hover, QSpinBox:hover {{ background: {t['hover']}; }}
    QPushButton:pressed {{ background: {t['track']}; }}
    QPushButton:focus, QComboBox:focus, QSpinBox:focus, QCheckBox:focus {{
        border: 1px solid {t['focus']};
    }}
    QPushButton[kind="primary"] {{ background: {t['accent']}; color: {t['white']}; border: 2px solid transparent; }}
    QPushButton[kind="primary"]:hover {{ background: {t['focus']}; }}
    QPushButton[kind="primary"]:focus {{ border: 2px solid {t['text']}; }}
    QPushButton[kind="nav"] {{ text-align: left; padding-left: 12px; border-color: transparent; background: transparent; color: {t['muted']}; }}
    QPushButton[kind="nav"]:hover {{ background: {t['hover']}; color: {t['text']}; }}
    QPushButton[kind="nav"]:checked {{ background: {t['active']}; color: {t['accent']}; border-left: 2px solid {t['accent']}; padding-left: 11px; }}
    QPushButton[kind="nav"]:focus {{ border: 1px solid {t['focus']}; }}
    QPushButton[kind="nav"][compact="true"] {{ padding: 0px; text-align: center; }}
    QPushButton[kind="square"] {{ padding: 0px; }}
    QComboBox {{ padding-left: 11px; padding-right: 24px; }}
    QComboBox::drop-down {{ width: 24px; border: none; }}
    QComboBox::down-arrow {{ image: none; width: 0; height: 0; }}
    QComboBox QAbstractItemView {{ background: {t['card']}; color: {t['text']};
        selection-background-color: {t['active']}; selection-color: {t['text']};
        border: 1px solid {t['line']}; outline: none; }}
    QCheckBox {{ min-height: 42px; padding: 0 8px; spacing: 9px;
        border: 1px solid transparent; border-radius: 7px; }}
    QCheckBox::indicator {{ width: 18px; height: 18px; }}
    QScrollArea {{ background: transparent; border: 0; }}
    QScrollBar:vertical {{ background: {t['bg']}; width: 12px; margin: 3px 0; }}
    QScrollBar::handle:vertical {{ background: {t['track']}; border-radius: 4px; min-height: 26px; margin: 0 2px; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
    QToolTip {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['line']}; padding: 5px; }}
    """
