"""Small Qt widgets shared by the desktop views."""

from PySide6.QtCore import QByteArray, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QComboBox, QFrame, QLabel, QPushButton, QSizePolicy, QWidget

from .theme import DARK, text_font
from .warnings import Level

SVG = {
    "pulse": '<path d="M2 12h4l3-7 4 14 3-7h6"/>',
    "overview": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    "performance": '<path d="M4 4v16h16M7 15l4-5 4 2 5-6"/>',
    "system": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8m-4-4v4"/>',
    "settings": '<path d="m9.5 3-.7 2.4-2 .9-2.3-.7-2 3.4 1.7 1.7v2.6l-1.7 1.7 2 3.4 2.3-.7 2 .9.7 2.4h5l.7-2.4 2-.9 2.3.7 2-3.4-1.7-1.7v-2.6l1.7-1.7-2-3.4-2.3.7-2-.9-.7-2.4z"/><circle cx="12" cy="12" r="3"/>',
    "about": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.01"/>',
    "cpu": '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx=".5"/><path d="M9 3v3m6-3v3M9 18v3m6-3v3M3 9h3m-3 6h3m12-6h3m-3 6h3"/>',
    "ram": '<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
    "disk": '<rect x="3" y="12" width="18" height="7" rx="2"/><path d="m3.5 13 3-7a2 2 0 0 1 2-1h7a2 2 0 0 1 2 1l3 7M7 15.5h.01m4 0h.01"/>',
    "board": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 8h4v4H8zm7 0h2m-2 3h2m-9 4h8m-4 0v2"/>',
    "battery": '<rect x="2" y="7" width="17" height="10" rx="2"/><path d="M22 11v2M6 10v4m4-4v4"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"/>',
    "bell": '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>',
    "refresh": '<path d="M20 7v5h-5M4 17v-5h5"/><path d="M6 7a7 7 0 0 1 12-1l2 4M4 14l2 4a7 7 0 0 0 12-1"/>',
    "check": '<path d="m5 12 4 4L19 6"/>',
    "warning": '<path d="m10.3 4-8 14a1.5 1.5 0 0 0 1.3 2.2h16.8a1.5 1.5 0 0 0 1.3-2.2l-8-14a2 2 0 0 0-3.4 0ZM12 9v4m0 3.5h.01"/>',
    "minus": '<path d="M6 12h12"/>',
    "plus": '<path d="M6 12h12m-6-6v12"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "chevron": '<path d="m6 9 6 6 6-6"/>',
    "chevron_right": '<path d="m9 6 6 6-6 6"/>',
    "arrow_left": '<path d="M19 12H5m6 6-6-6 6-6"/>',
    "dot": '<circle cx="12" cy="12" r="5" fill="currentColor" stroke="none"/>',
    "radio_on": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5" fill="currentColor" stroke="none"/>',
    "radio_off": '<circle cx="12" cy="12" r="9"/>',
}


def icon_pixmap(name, color, size, ratio=1.0):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'color="{color}" stroke="{color}" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round">{SVG[name]}</svg>'
    )
    pixmap = QPixmap(round(size * ratio), round(size * ratio))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return pixmap


class ScaledLabel(QLabel):
    """QLabel that remembers its base pixel size so text scaling applies cleanly everywhere."""

    def __init__(self, value="", size=14, tone="", *, bold=False, mono=False, wrap=False):
        super().__init__(value)
        self._base_size = size
        self._bold = bold
        self._mono = mono
        self.setProperty("tone", tone)
        self.setWordWrap(wrap)
        self.apply_scale()

    def set_base_font(self, size, bold=None, mono=None):
        self._base_size = size
        if bold is not None:
            self._bold = bold
        if mono is not None:
            self._mono = mono
        self.apply_scale()

    def apply_scale(self):
        weight = QFont.Weight.DemiBold if self._bold else QFont.Weight.Normal
        self.setFont(text_font(self._base_size, weight, self._mono))


def label(value="", size=14, tone="", *, bold=False, mono=False, wrap=False):
    return ScaledLabel(value, size, tone, bold=bold, mono=mono, wrap=wrap)


def set_role(widget, name, value):
    if widget.property(name) != value:
        widget.setProperty(name, value)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()


def panel(kind="card"):
    frame = QFrame()
    frame.setProperty("panel", kind)
    return frame


class Icon(QLabel):
    def __init__(self, name, tone="muted", size=18, box=None, chip=None):
        super().__init__()
        self.name, self.tone, self.icon_size = name, tone, size
        self.tokens = DARK
        self.setFixedSize(box or size, box or size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if chip:
            self.setProperty("chip", chip)
        self.apply_theme(DARK)

    def apply_theme(self, tokens):
        self.tokens = tokens
        color = tokens.get(self.tone, tokens["muted"])
        self.setPixmap(icon_pixmap(self.name, color, self.icon_size, self.devicePixelRatioF()))

    def set_icon(self, name, tone):
        if (name, tone) != (self.name, self.tone):
            self.name, self.tone = name, tone
            self.apply_theme(self.tokens)


class IconButton(QPushButton):
    def __init__(self, text, icon, kind="", tone="text"):
        super().__init__(text)
        self.icon_name, self.tone, self.tokens = icon, tone, DARK
        self.setProperty("kind", kind)
        self.setIconSize(QSize(18, 18))
        self.setFont(text_font(14, QFont.Weight.DemiBold if kind == "nav" else QFont.Weight.Normal))
        if kind == "nav":
            self.toggled.connect(lambda _: self.apply_theme(self.tokens))
        self.apply_theme(DARK)

    def apply_theme(self, tokens):
        self.tokens = tokens
        tone = "accent_text" if self.isChecked() and self.property("kind") == "nav" else self.tone
        color = tokens.get(tone, tokens["text"])
        self.setIcon(QIcon(icon_pixmap(self.icon_name, color, 18, self.devicePixelRatioF())))

    def apply_scale(self):
        self.setFont(text_font(14, QFont.Weight.DemiBold if self.property("kind") == "nav" else QFont.Weight.Normal))


class ThemeChoice(QComboBox):
    def __init__(self, value, *, compact=False):
        super().__init__()
        self.tokens = DARK
        self.setAccessibleName("Appearance theme")
        for name in ("Dark", "Light", "System"):
            self.addItem(name if compact else ("Follow System Appearance" if name == "System" else f"{name} Theme"), name)
        self.sync(value)
        self.setMinimumWidth(100 if compact else 210)

    def sync(self, value):
        self.setCurrentIndex(self.findData(value))

    def apply_theme(self, tokens):
        self.tokens = tokens
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.drawPixmap(self.width() - 24, (self.height() - 15) // 2,
                           icon_pixmap("chevron", self.tokens["muted"], 15, self.devicePixelRatioF()))
        painter.end()


class Progress(QWidget):
    def __init__(self, metric, height=10):
        super().__init__()
        self.metric_key, self.usage, self.level, self.tokens = metric, None, Level.UNAVAILABLE, DARK
        self.bar_height = height
        self.setFixedHeight(height)

    def apply_theme(self, tokens):
        self.tokens = tokens
        self.update()

    def set_value(self, usage, level):
        self.usage, self.level = usage, level
        self.setAccessibleName("Usage unavailable" if usage is None else f"{usage:.1f}% usage")
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        radius = self.bar_height / 2
        painter.setBrush(QColor(self.tokens["track"]))
        painter.drawRoundedRect(QRectF(0, 0, self.width(), self.bar_height), radius, radius)
        if self.usage and self.usage > 0:
            fill_color = self.tokens["warning"] if self.level is Level.WARNING else self.tokens["bar"]
            painter.setBrush(QColor(fill_color))
            fill_w = max(self.bar_height, self.width() * min(100, self.usage) / 100)
            painter.drawRoundedRect(QRectF(0, 0, fill_w, self.bar_height), radius, radius)


class Trend(QWidget):
    def __init__(self, metric, large=False):
        super().__init__()
        self.metric_key, self.large, self.tokens, self.values = metric, large, DARK, []
        self.setMinimumWidth(60)
        self.setFixedHeight(170 if large else 48)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def apply_theme(self, tokens):
        self.tokens = tokens
        self.update()

    def set_history(self, values):
        self.values = list(values)
        self.setAccessibleName(f"{self.metric_key.upper()} trend; {sum(v is not None for v in values)} valid readings")
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, top = (48, 12) if self.large else (2, 4)
        width, height = self.width() - left - 6, self.height() - top - 8
        if self.large:
            painter.setFont(text_font(12, mono=True))
            for value in (100, 75, 50, 25, 0):
                y = top + height * (1 - value / 100)
                painter.setPen(QColor(self.tokens["line"]))
                painter.drawLine(QPointF(left, y), QPointF(left + width, y))
                painter.setPen(QColor(self.tokens["muted"]))
                painter.drawText(QPointF(0, y + 4), f"{value}%")
        else:
            painter.setPen(QColor(self.tokens["line"]))
            painter.drawLine(QPointF(left, top + height), QPointF(left + width, top + height))
        path = QPainterPath()
        fill_path = QPainterPath()
        active = False
        first_point = None
        last_point = None
        points = []
        for index, value in enumerate(self.values):
            if value is None:
                active = False
                continue
            point = QPointF(left + width * index / max(1, len(self.values) - 1), top + height * (1 - value / 100))
            points.append(point)
            if active:
                path.lineTo(point)
                if self.large:
                    fill_path.lineTo(point)
            else:
                path.moveTo(point)
                if self.large:
                    first_point = point
                    fill_path.moveTo(point)
            last_point = point
            active = True

        color = QColor(self.tokens[self.metric_key])
        if self.large and first_point is not None and last_point is not None and len(points) >= 2:
            area = QColor(color)
            area.setAlpha(38)
            fill_path.lineTo(QPointF(last_point.x(), top + height))
            fill_path.lineTo(QPointF(first_point.x(), top + height))
            fill_path.closeSubpath()
            painter.setBrush(area)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPath(fill_path)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(color, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPath(path)
        if points and self.values[-1] is not None:
            painter.setBrush(color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(points[-1], 3.5, 3.5)
