"""Qt views: Overview, Performance, System Details, Settings (hub + subpages), and About."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QFrame, QGridLayout, QHBoxLayout,
    QPushButton, QScrollArea, QSlider, QStackedWidget, QVBoxLayout, QWidget,
)

from . import VERSION
from .readings import METRICS
from .warnings import Level, evaluate
from .widgets import Icon, IconButton, Progress, Trend, label, panel, set_role

METRIC_INFO = {
    "cpu": ("CPU", "CPU Monitoring", "High CPU usage"),
    "ram": ("RAM", "Memory Monitoring", "High memory usage"),
    "disk": ("Disk", "Disk Monitoring", "High disk usage"),
}


def row(parent=None, gap=10):
    layout = QHBoxLayout(parent)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(gap)
    return layout


def column(parent=None, gap=8, margins=(0, 0, 0, 0)):
    layout = QVBoxLayout(parent)
    layout.setContentsMargins(*margins)
    layout.setSpacing(gap)
    return layout


def fmt_pct(usage):
    if usage is None:
        return "Unavailable"
    return f"{usage:.1f}".removesuffix(".0") + "%"


def fmt_gb(value):
    if value is None:
        return "—"
    return f"{value:.1f}".removesuffix(".0") + " GB"


class ScrollPage(QScrollArea):
    resized = Signal(int)

    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body = QWidget()
        self.body.setObjectName("pageBody")
        self.body.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.content = column(self.body, 22, (34, 28, 34, 30))
        self.setWidget(self.body)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.resized.emit(self.viewport().width())


class Reflow(QWidget):
    def __init__(self, items, gap=14):
        super().__init__()
        self.items = items
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(gap)
        self.cols = 0
        self.arrange(3)

    def arrange(self, cols):
        cols = max(1, cols)
        if self.cols == cols:
            return
        self.cols = cols
        for i in range(max(len(self.items), cols)):
            self.grid.setColumnStretch(i, 1 if i < cols else 0)
        for i, widget in enumerate(self.items):
            self.grid.removeWidget(widget)
            self.grid.addWidget(widget, i // cols, i % cols)


class ClickableCard(QFrame):
    clicked = Signal()

    def __init__(self, kind="hub"):
        super().__init__()
        self.setProperty("panel", kind)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


# ---------------------------------------------------------------------------
# 1. OVERVIEW (Simple clean layout matching reference screenshot)
# ---------------------------------------------------------------------------
class SimpleMetricCard(QWidget):
    def __init__(self, key):
        super().__init__()
        self.key = key
        frame = panel()
        column(self, 0).addWidget(frame)
        layout = column(frame, 14, (20, 18, 20, 18))

        head = row(gap=10)
        head.addWidget(Icon(key, key, 18, 34, key))
        head.addWidget(label(METRIC_INFO[key][0], 15, bold=True), 1)
        layout.addLayout(head)

        self.value = label("—", 36, bold=True)
        layout.addWidget(self.value)

        self.progress = Progress(key, height=10)
        layout.addWidget(self.progress)

        if key == "cpu":
            layout.addWidget(panel("line"))
            st = row(gap=6)
            self.state_icon = Icon("check", "accent", 14)
            self.state_label = label("Normal", 13, "muted")
            st.addWidget(self.state_icon)
            st.addWidget(self.state_label, 1)
            layout.addLayout(st)
            self.used_lbl = None
            self.total_lbl = None
        else:
            meta = row(gap=12)
            left = column(gap=2)
            left.addWidget(label("Used", 12, "muted"))
            self.used_lbl = label("—", 14, bold=True)
            left.addWidget(self.used_lbl)
            right = column(gap=2)
            right.addWidget(label("Total", 12, "muted"))
            self.total_lbl = label("—", 14, bold=True)
            right.addWidget(self.total_lbl)
            meta.addLayout(left, 1)
            meta.addLayout(right, 1)
            layout.addLayout(meta)
            self.state_icon = None
            self.state_label = None

        layout.addStretch(0)

    def render_reading(self, reading, threshold):
        level = evaluate(reading, threshold)
        usage = reading.usage
        self.value.set_base_font(22 if usage is None else 36, bold=True)
        self.value.setText(fmt_pct(usage))
        self.progress.set_value(usage, level)

        if self.key == "cpu":
            tone, ico, text = {
                Level.NORMAL: ("muted", "check", "Normal"),
                Level.WARNING: ("warning", "warning", f"Warning (≥ {threshold}%)"),
                Level.UNAVAILABLE: ("muted", "minus", "Unavailable"),
            }[level]
            self.state_icon.set_icon(ico, "accent" if level is Level.NORMAL else tone)
            set_role(self.state_label, "tone", tone)
            self.state_label.setText(text)
        else:
            if reading.has_capacity:
                self.used_lbl.setText(fmt_gb(reading.used))
                self.total_lbl.setText(fmt_gb(reading.total))
            else:
                self.used_lbl.setText("—")
                self.total_lbl.setText("—")


class StatusRow(QWidget):
    def __init__(self, key):
        super().__init__()
        self.key = key
        layout = row(self, gap=12)
        layout.setContentsMargins(2, 12, 2, 12)
        layout.addWidget(Icon(key, "muted", 16, 22))
        layout.addWidget(label(METRIC_INFO[key][0], 14, bold=True), 1)
        self.state_icon = Icon("check", "accent", 14)
        self.state_text = label("Normal", 13, "muted")
        layout.addWidget(self.state_icon)
        layout.addWidget(self.state_text)

    def render_reading(self, reading, threshold):
        level = evaluate(reading, threshold)
        tone, ico, text = {
            Level.NORMAL: ("muted", "check", "Normal"),
            Level.WARNING: ("warning", "warning", "Warning"),
            Level.UNAVAILABLE: ("muted", "minus", "Unavailable"),
        }[level]
        self.state_icon.set_icon(ico, "accent" if level is Level.NORMAL else tone)
        set_role(self.state_text, "tone", tone)
        self.state_text.setText(text)


class Dashboard(ScrollPage):
    refresh_requested = Signal()

    def __init__(self):
        super().__init__()
        header = column(gap=4)
        header.addWidget(label("Overview", 30, bold=True))
        header.addWidget(label("A quick look at your system performance.", 14, "muted", wrap=True))
        self.content.addLayout(header)

        self.cards = {key: SimpleMetricCard(key) for key in METRICS}
        self.card_grid = Reflow(list(self.cards.values()), gap=16)
        self.content.addWidget(self.card_grid)

        status_section = column(gap=4)
        status_section.addSpacing(8)
        status_section.addWidget(label("Performance Status", 18, bold=True))
        status_section.addSpacing(4)
        self.status_rows = {}
        for idx, key in enumerate(METRICS):
            if idx:
                status_section.addWidget(panel("line"))
            srow = StatusRow(key)
            self.status_rows[key] = srow
            status_section.addWidget(srow)
        status_section.addWidget(panel("line"))
        self.content.addLayout(status_section)

        self.content.addStretch()
        self.resized.connect(self.reflow)

    def reflow(self, width):
        cols = 3 if width >= 780 else 2 if width >= 610 else 1
        self.card_grid.arrange(cols)
        margin = 34 if width >= 700 else 20
        self.content.setContentsMargins(margin, 28, margin, 30)

    def render_metric(self, key, reading, threshold, history):
        self.cards[key].render_reading(reading, threshold)
        self.status_rows[key].render_reading(reading, threshold)


# ---------------------------------------------------------------------------
# 2. PERFORMANCE (Detailed live view with per-core, swap & partition stats)
# ---------------------------------------------------------------------------
class StatPill(QWidget):
    def __init__(self, caption):
        super().__init__()
        box = panel("inner")
        column(self, 0).addWidget(box)
        inner = column(box, 2, (12, 8, 12, 8))
        inner.addWidget(label(caption, 11, "muted"))
        self.val = label("—", 14, bold=True, mono=True)
        inner.addWidget(self.val)

    def set_value(self, text):
        self.val.setText(text)


class Performance(ScrollPage):
    refresh_requested = Signal()

    def __init__(self):
        super().__init__()
        intro = row(gap=12)
        head = column(gap=4)
        head.addWidget(label("Performance", 30, bold=True))
        head.addWidget(label("Detailed live utilization, history, and subsystem breakdowns.", 14, "muted"))
        intro.addLayout(head, 1)
        refresh = IconButton("Refresh", "refresh", "primary", "text")
        refresh.clicked.connect(self.refresh_requested)
        intro.addWidget(refresh, alignment=Qt.AlignmentFlag.AlignTop)
        self.content.addLayout(intro)

        self.charts = {}
        self.summaries = {}
        self.stats = {}
        self.extra_containers = {}
        self._core_bars = []
        self._part_bars = {}

        for key in METRICS:
            card = panel()
            layout = column(card, 12, (20, 18, 20, 16))
            heading = row(gap=10)
            heading.addWidget(Icon(key, key, 19, 36, key))
            title_col = column(gap=1)
            title_col.addWidget(label(METRIC_INFO[key][1], 16, bold=True))
            self.summaries[key] = label("Waiting for readings…", 13, "muted")
            title_col.addWidget(self.summaries[key])
            heading.addLayout(title_col, 1)
            layout.addLayout(heading)

            # Stats strip
            strip = row(gap=10)
            if key == "cpu":
                pills = {
                    "cur": StatPill("Current"),
                    "avg": StatPill("Session Avg"),
                    "max": StatPill("Session Peak"),
                    "freq": StatPill("Clock Speed"),
                    "cores": StatPill("Cores / Threads"),
                }
            elif key == "ram":
                pills = {
                    "cur": StatPill("Usage"),
                    "used": StatPill("Used"),
                    "avail": StatPill("Available"),
                    "total": StatPill("Total"),
                    "swap": StatPill("Swap Used"),
                }
            else:
                pills = {
                    "cur": StatPill("Usage"),
                    "used": StatPill("Used"),
                    "avail": StatPill("Free"),
                    "total": StatPill("Total"),
                    "thresh": StatPill("Warning At"),
                }
            self.stats[key] = pills
            for pill in pills.values():
                strip.addWidget(pill, 1)
            layout.addLayout(strip)

            self.charts[key] = Trend(key, large=True)
            layout.addWidget(self.charts[key])

            axis = row()
            axis.addWidget(label("Oldest sample", 11, "muted", mono=True))
            axis.addStretch()
            axis.addWidget(label("Latest sample", 11, "muted", mono=True))
            layout.addLayout(axis)

            extra = QWidget()
            extra_layout = column(extra, 8)
            self.extra_containers[key] = extra_layout
            layout.addWidget(extra)

            self.content.addWidget(card)

        self.content.addStretch()

    def _update_core_bars(self, per_core):
        layout = self.extra_containers["cpu"]
        if not per_core:
            return
        if len(self._core_bars) != len(per_core):
            while layout.count():
                item = layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            self._core_bars = []
            layout.addWidget(panel("line"))
            layout.addWidget(label("Logical Core Utilization", 13, "muted", bold=True))
            grid = QGridLayout()
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(10)
            cols = 4 if len(per_core) >= 4 else len(per_core)
            for idx in range(len(per_core)):
                cell = column(gap=3)
                top = row(gap=4)
                top.addWidget(label(f"Core {idx}", 11, "muted"))
                val = label("0%", 11, mono=True)
                top.addStretch()
                top.addWidget(val)
                cell.addLayout(top)
                bar = Progress("cpu", height=6)
                cell.addWidget(bar)
                wrapper = QWidget()
                wrapper.setLayout(cell)
                grid.addWidget(wrapper, idx // cols, idx % cols)
                self._core_bars.append((val, bar))
            grid_widget = QWidget()
            grid_widget.setLayout(grid)
            layout.addWidget(grid_widget)
        for (val_lbl, bar), pct in zip(self._core_bars, per_core):
            val_lbl.setText(f"{pct:.0f}%")
            bar.set_value(pct, Level.NORMAL if pct < 85 else Level.WARNING)

    def _update_partitions(self, partitions):
        layout = self.extra_containers["disk"]
        if not partitions:
            return
        valid = [p for p in partitions if p.get("status") == "available"]
        if not valid:
            return
        keys = [p["mountpoint"] for p in valid]
        if list(self._part_bars.keys()) != keys:
            while layout.count():
                item = layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            self._part_bars = {}
            layout.addWidget(panel("line"))
            layout.addWidget(label("Partitions & Volumes", 13, "muted", bold=True))
            for p in valid:
                mp = p["mountpoint"]
                fs = p.get("filesystem") or ""
                item_col = column(gap=3)
                top = row(gap=6)
                top.addWidget(label(f"{mp}  {fs}".strip(), 12, bold=True))
                top.addStretch()
                info_lbl = label("—", 12, "muted", mono=True)
                top.addWidget(info_lbl)
                item_col.addLayout(top)
                bar = Progress("disk", height=7)
                item_col.addWidget(bar)
                wrap = QWidget()
                wrap.setLayout(item_col)
                layout.addWidget(wrap)
                self._part_bars[mp] = (info_lbl, bar)
        for p in valid:
            mp = p["mountpoint"]
            info_lbl, bar = self._part_bars[mp]
            pct = p.get("usage_percent") or 0.0
            used = p.get("used_gb")
            total = p.get("total_gb")
            info_lbl.setText(f"{fmt_gb(used)} / {fmt_gb(total)} ({pct:.1f}%)")
            bar.set_value(pct, Level.WARNING if pct >= 90 else Level.NORMAL)

    def render_metric(self, key, reading, history, threshold=80, details=None):
        self.charts[key].set_history(history)
        usage = reading.usage
        valid = [v for v in history if v is not None]
        avg = sum(valid) / len(valid) if valid else None
        peak = max(valid) if valid else None
        details = details or {}

        self.summaries[key].setText(
            "Unavailable" if usage is None else f"Current {fmt_pct(usage)} · Warning threshold {threshold}%"
        )

        pills = self.stats[key]
        pills["cur"].set_value(fmt_pct(usage))
        if key == "cpu":
            pills["avg"].set_value(fmt_pct(avg))
            pills["max"].set_value(fmt_pct(peak))
            freq = details.get("cpu_freq_mhz")
            pills["freq"].set_value(f"{freq:.0f} MHz" if freq else "—")
            phys = details.get("cpu_physical_cores")
            log = details.get("cpu_logical_cores")
            pills["cores"].set_value(f"{phys}C / {log}T" if phys and log else "—")
            self._update_core_bars(details.get("cpu_per_core") or [])
        elif key == "ram":
            if reading.has_capacity:
                pills["used"].set_value(fmt_gb(reading.used))
                pills["avail"].set_value(fmt_gb(reading.total - reading.used))
                pills["total"].set_value(fmt_gb(reading.total))
            swap_used = details.get("swap_used_gb")
            swap_total = details.get("swap_total_gb")
            if swap_total is not None and swap_used is not None:
                pills["swap"].set_value(f"{swap_used:g} / {swap_total:g} GB")
            else:
                pills["swap"].set_value("—")
        else:
            if reading.has_capacity:
                pills["used"].set_value(fmt_gb(reading.used))
                pills["avail"].set_value(fmt_gb(reading.total - reading.used))
                pills["total"].set_value(fmt_gb(reading.total))
            pills["thresh"].set_value(f"{threshold}%")
            self._update_partitions(details.get("partitions") or [])


# ---------------------------------------------------------------------------
# 3. SYSTEM DETAILS (All hardware specs listed in one place)
# ---------------------------------------------------------------------------
class SpecSection(QWidget):
    def __init__(self, icon_name, chip, title):
        super().__init__()
        self.frame = panel()
        column(self, 0).addWidget(self.frame)
        self.layout = column(self.frame, 8, (20, 16, 20, 16))
        head = row(gap=10)
        head.addWidget(Icon(icon_name, chip if chip in ("cpu", "ram", "disk") else "accent", 18, 34, chip))
        head.addWidget(label(title, 16, bold=True), 1)
        self.layout.addLayout(head)
        self.rows_box = QWidget()
        self.rows_layout = column(self.rows_box, 0)
        self.layout.addWidget(self.rows_box)

    def set_rows(self, items):
        while self.rows_layout.count():
            child = self.rows_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        if not items:
            self.rows_layout.addWidget(label("No information available.", 13, "muted"))
            return
        for idx, (k, v) in enumerate(items):
            if idx:
                self.rows_layout.addWidget(panel("line"))
            r = QWidget()
            rl = row(r, gap=14)
            rl.setContentsMargins(0, 8, 0, 8)
            kl = label(str(k), 13, "muted", wrap=True)
            kl.setMinimumWidth(190)
            vl = label(str(v), 13, bold=True, wrap=True)
            vl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            rl.addWidget(kl)
            rl.addWidget(vl, 1)
            self.rows_layout.addWidget(r)


class SystemDetails(ScrollPage):
    refresh_requested = Signal()

    def __init__(self, details_loader=None):
        super().__init__()
        self.details_loader = details_loader
        intro = row(gap=12)
        head = column(gap=4)
        head.addWidget(label("System Details", 30, bold=True))
        head.addWidget(label("All hardware, processor, memory, storage, motherboard, display, and battery info in one place.", 14, "muted", wrap=True))
        intro.addLayout(head, 1)
        self.refresh_btn = IconButton("Rescan", "refresh", "primary", "text")
        self.refresh_btn.clicked.connect(self.reload)
        intro.addWidget(self.refresh_btn, alignment=Qt.AlignmentFlag.AlignTop)
        self.content.addLayout(intro)

        self.sections = {
            "system": SpecSection("system", "good", "Device & Operating System"),
            "cpu": SpecSection("cpu", "cpu", "Processor (CPU)"),
            "ram": SpecSection("ram", "ram", "Memory (RAM)"),
            "storage": SpecSection("disk", "disk", "Storage Drives & Volumes"),
            "motherboard": SpecSection("board", "good", "Motherboard & BIOS"),
            "display": SpecSection("system", "disk", "Display & Graphics"),
            "battery": SpecSection("battery", "cpu", "Battery & Power"),
        }
        for section in self.sections.values():
            self.content.addWidget(section)
        self.content.addStretch()

        self._loaded = False

    def ensure_loaded(self):
        if not self._loaded:
            self.reload()

    def reload(self):
        self._loaded = True
        data = self.details_loader() if self.details_loader else {}
        for key, section in self.sections.items():
            section.set_rows(data.get(key, []))


# ---------------------------------------------------------------------------
# 4. SETTINGS (Hub + System + Personalization + Monitoring + Thresholds + About)
# ---------------------------------------------------------------------------
class SettingsHubCard(ClickableCard):
    def __init__(self, icon_name, title, description):
        super().__init__("hub")
        layout = row(self, gap=14)
        layout.setContentsMargins(20, 20, 18, 20)
        icon = Icon(icon_name, "accent_text", 20, 42, "good")
        layout.addWidget(icon, alignment=Qt.AlignmentFlag.AlignTop)
        text = column(gap=4)
        text.addWidget(label(title, 15, bold=True))
        text.addWidget(label(description, 13, "muted", wrap=True))
        layout.addLayout(text, 1)
        layout.addWidget(Icon("chevron_right", "muted", 16))


class ModeCard(ClickableCard):
    def __init__(self, value, title, subtitle):
        super().__init__("selectable")
        self.value = value
        layout = column(self, 6, (18, 16, 18, 16))
        head = row(gap=8)
        self.radio = Icon("radio_off", "muted", 18)
        head.addWidget(self.radio)
        head.addWidget(label(title, 14, bold=True), 1)
        layout.addLayout(head)
        layout.addWidget(label(subtitle, 12, "muted", wrap=True))

    def set_selected(self, selected):
        set_role(self, "selected", "true" if selected else "false")
        self.radio.set_icon("radio_on" if selected else "radio_off", "accent_text" if selected else "muted")


class Settings(ScrollPage):
    refresh_requested = Signal()

    def __init__(self, preferences):
        super().__init__()
        self.preferences = preferences
        self.content.setContentsMargins(34, 24, 34, 30)

        self.sub_stack = QStackedWidget()
        self.content.addWidget(self.sub_stack)
        self.content.addStretch()

        # Page 0: Settings Hub (Image 1)
        self.sub_stack.addWidget(self._build_hub())
        # Page 1: System
        self.sub_stack.addWidget(self._build_system())
        # Page 2: Personalization (Image 4)
        self.sub_stack.addWidget(self._build_personalization())
        # Page 3: Monitoring
        self.sub_stack.addWidget(self._build_monitoring())
        # Page 4: Notifications / Thresholds (Image 3)
        self.sub_stack.addWidget(self._build_thresholds())
        # Page 5: About
        self.sub_stack.addWidget(self._build_about_subpage())

        self.show_hub()

    def _back_header(self, title, subtitle):
        wrap = QWidget()
        layout = column(wrap, 6)
        back = IconButton("Back to Settings", "arrow_left", "ghost", "muted")
        back.clicked.connect(self.show_hub)
        top = row()
        top.addWidget(back)
        top.addStretch()
        layout.addLayout(top)
        layout.addWidget(label(title, 28, bold=True))
        layout.addWidget(label(subtitle, 14, "muted", wrap=True))
        return wrap

    def _build_hub(self):
        page = QWidget()
        layout = column(page, 20)
        head = column(gap=4)
        head.addWidget(label("Settings", 30, bold=True))
        head.addWidget(label("Customize your System Monitor experience.", 14, "muted"))
        layout.addLayout(head)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(14)

        items = [
            ("system", "System", "General, startup, and refresh preferences.", 1),
            ("sun", "Personalization", "Theme, text size, and appearance preview.", 2),
            ("performance", "Monitoring", "Update status and monitoring refresh options.", 3),
            ("bell", "Notifications", "Performance warning thresholds for CPU, RAM, and disk.", 4),
            ("about", "About", "Application version and project information.", 5),
        ]
        for idx, (ico, title, desc, target) in enumerate(items):
            card = SettingsHubCard(ico, title, desc)
            card.clicked.connect(lambda t=target: self.sub_stack.setCurrentIndex(t))
            grid.addWidget(card, idx // 3, idx % 3)
        for c in range(3):
            grid.setColumnStretch(c, 1)
        layout.addLayout(grid)
        layout.addStretch()
        return page

    def _build_system(self):
        page = QWidget()
        layout = column(page, 18)
        layout.addWidget(self._back_header("System", "General, startup, and refresh preferences."))
        card = panel()
        cl = column(card, 14, (22, 20, 22, 20))

        self.sys_auto = QCheckBox("Enable automatic live updates")
        self.sys_auto.setChecked(self.preferences.auto)
        self.sys_auto.toggled.connect(self._on_auto_changed)
        cl.addWidget(self.sys_auto)
        cl.addWidget(panel("line"))

        cl.addWidget(label("Default Refresh Interval", 14, bold=True))
        cl.addWidget(label("How often CPU, RAM, and disk readings are collected (1–60 seconds).", 13, "muted", wrap=True))
        srow = row(gap=14)
        self.sys_interval_slider = QSlider(Qt.Orientation.Horizontal)
        self.sys_interval_slider.setRange(1, 60)
        self.sys_interval_slider.setValue(self.preferences.interval)
        self.sys_interval_lbl = label(f"{self.preferences.interval} s", 14, bold=True, mono=True)
        self.sys_interval_lbl.setMinimumWidth(48)
        self.sys_interval_slider.valueChanged.connect(self._on_interval_changed)
        srow.addWidget(self.sys_interval_slider, 1)
        srow.addWidget(self.sys_interval_lbl)
        cl.addLayout(srow)

        layout.addWidget(card)
        layout.addStretch()
        return page

    def _build_personalization(self):
        page = QWidget()
        layout = column(page, 20)
        layout.addWidget(self._back_header("Personalization", "Theme, text size, and appearance preview."))

        # Theme modes
        layout.addWidget(label("Choose Your Mode", 17, bold=True))
        mode_row = row(gap=12)
        self.mode_cards = {}
        modes = [
            ("Light", "Light", "Warm surfaces with dark text."),
            ("Dark", "Dark", "Charcoal surfaces with light text."),
            ("System", "Use System Settings", "Follow your device's appearance."),
        ]
        for val, title, sub in modes:
            mc = ModeCard(val, title, sub)
            mc.clicked.connect(lambda v=val: self.preferences.set_theme(v))
            self.mode_cards[val] = mc
            mode_row.addWidget(mc, 1)
        layout.addLayout(mode_row)
        self.sync_theme_cards(self.preferences.theme)

        # Text size presets + slider
        size_section = column(gap=10)
        size_section.addWidget(label("Make Everything Easier to See", 17, bold=True))
        size_section.addWidget(label("Adjust the text size throughout the application to make information easier to read.", 13, "muted", wrap=True))

        presets_row = row(gap=10)
        self.preset_group = QButtonGroup(self)
        self.preset_group.setExclusive(True)
        self.preset_buttons = {}
        for title, val in (("Small 90%", 90), ("Default 100%", 100), ("Large 110%", 110), ("Extra Large 125%", 125)):
            btn = QPushButton(title)
            btn.setProperty("kind", "preset")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _, v=val: self.preferences.set_text_scale(v))
            self.preset_group.addButton(btn, val)
            self.preset_buttons[val] = btn
            presets_row.addWidget(btn)
        presets_row.addStretch()
        size_section.addLayout(presets_row)

        size_section.addWidget(label("Interface text size", 13, bold=True))
        slider_row = row(gap=16)
        self.scale_slider = QSlider(Qt.Orientation.Horizontal)
        self.scale_slider.setRange(90, 125)
        self.scale_slider.setValue(self.preferences.text_scale)
        self.scale_slider.valueChanged.connect(self.preferences.set_text_scale)
        self.scale_lbl = label(f"{self.preferences.text_scale}%", 14, bold=True, mono=True)
        self.scale_lbl.setMinimumWidth(52)
        slider_row.addWidget(self.scale_slider, 1)
        slider_row.addWidget(self.scale_lbl)
        size_section.addLayout(slider_row)
        layout.addLayout(size_section)

        # Appearance Preview box
        preview = panel("card")
        pl = column(preview, 10, (20, 16, 20, 16))
        p_head = row()
        p_head.addWidget(label("Appearance Preview", 13, "muted", bold=True), 1)
        self.preview_pct_lbl = label(f"{self.preferences.text_scale}%", 13, "muted", mono=True)
        p_head.addWidget(self.preview_pct_lbl)
        pl.addLayout(p_head)
        pl.addWidget(panel("line"))
        p_body = row()
        left = column(gap=2)
        left.addWidget(label("CPU usage", 14, bold=True))
        left.addWidget(label("Sample system reading", 12, "muted"))
        p_body.addLayout(left, 1)
        p_body.addWidget(label("42%", 20, bold=True, mono=True))
        pl.addLayout(p_body)
        layout.addWidget(preview)

        self.sync_scale_controls(self.preferences.text_scale)
        layout.addStretch()
        return page

    def _build_monitoring(self):
        page = QWidget()
        layout = column(page, 18)
        layout.addWidget(self._back_header("Monitoring", "Update status and monitoring refresh options."))
        card = panel()
        cl = column(card, 14, (22, 20, 22, 20))
        top = row(gap=10)
        top.addWidget(Icon("dot", "accent", 12))
        top.addWidget(label("Local system data collection active", 14, bold=True), 1)
        btn = IconButton("Refresh Now", "refresh", "primary", "text")
        btn.clicked.connect(self.refresh_requested)
        top.addWidget(btn)
        cl.addLayout(top)
        cl.addWidget(panel("line"))

        self.mon_auto = QCheckBox("Automatic background refresh")
        self.mon_auto.setChecked(self.preferences.auto)
        self.mon_auto.toggled.connect(self._on_auto_changed)
        cl.addWidget(self.mon_auto)

        cl.addWidget(label("Refresh interval", 14, bold=True))
        srow = row(gap=14)
        self.mon_interval_slider = QSlider(Qt.Orientation.Horizontal)
        self.mon_interval_slider.setRange(1, 60)
        self.mon_interval_slider.setValue(self.preferences.interval)
        self.mon_interval_lbl = label(f"{self.preferences.interval} s", 14, bold=True, mono=True)
        self.mon_interval_lbl.setMinimumWidth(48)
        self.mon_interval_slider.valueChanged.connect(self._on_interval_changed)
        srow.addWidget(self.mon_interval_slider, 1)
        srow.addWidget(self.mon_interval_lbl)
        cl.addLayout(srow)

        layout.addWidget(card)
        layout.addStretch()
        return page

    def _build_thresholds(self):
        page = QWidget()
        layout = column(page, 18)
        layout.addWidget(
            self._back_header(
                "Notifications",
                "Desktop alerts appear when usage reaches a warning threshold.",
            )
        )

        card = panel()
        cl = column(card, 16, (22, 20, 22, 20))
        self.thresh_sliders = {}
        self.thresh_labels = {}
        self.thresh_usage = {}
        self.thresh_status = {}

        for idx, key in enumerate(METRICS):
            if idx:
                cl.addWidget(panel("line"))
            head = row(gap=10)
            head.addWidget(Icon(key, key, 18, 34, key))
            head.addWidget(label(METRIC_INFO[key][1], 15, bold=True), 1)
            st_icon = Icon("check", "accent", 14)
            st_text = label("Normal", 13, "muted")
            head.addWidget(st_icon)
            head.addWidget(st_text)
            self.thresh_status[key] = (st_icon, st_text)
            cl.addLayout(head)

            usage_lbl = label("Current usage —", 13, "muted")
            self.thresh_usage[key] = usage_lbl
            cl.addWidget(usage_lbl)

            short_name = METRIC_INFO[key][0]
            cl.addWidget(label(f"{short_name} warning threshold", 13, bold=True))

            srow = row(gap=16)
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(1, 100)
            val = self.preferences.thresholds[key]
            slider.setValue(val)
            pct_lbl = label(f"{val}%", 14, bold=True, mono=True)
            pct_lbl.setMinimumWidth(48)
            slider.valueChanged.connect(lambda v, k=key, lbl=pct_lbl: self._on_threshold_changed(k, v, lbl))
            srow.addWidget(slider, 1)
            srow.addWidget(pct_lbl)
            cl.addLayout(srow)
            self.thresh_sliders[key] = slider
            self.thresh_labels[key] = pct_lbl

        layout.addWidget(card)
        layout.addStretch()
        return page

    def _build_about_subpage(self):
        page = QWidget()
        layout = column(page, 18)
        layout.addWidget(self._back_header("About", "Application version and project information."))
        layout.addWidget(build_about_card())
        layout.addWidget(build_tech_card())
        layout.addStretch()
        return page

    def show_hub(self):
        self.sub_stack.setCurrentIndex(0)

    def _on_auto_changed(self, checked):
        self.preferences.set_auto(checked)
        for cb in (self.sys_auto, self.mon_auto):
            if cb.isChecked() != checked:
                cb.blockSignals(True)
                cb.setChecked(checked)
                cb.blockSignals(False)

    def _on_interval_changed(self, value):
        self.preferences.set_interval(value)
        for sl, lbl in (
            (self.sys_interval_slider, self.sys_interval_lbl),
            (self.mon_interval_slider, self.mon_interval_lbl),
        ):
            if sl.value() != value:
                sl.blockSignals(True)
                sl.setValue(value)
                sl.blockSignals(False)
            lbl.setText(f"{value} s")

    def _on_threshold_changed(self, key, value, lbl):
        lbl.setText(f"{value}%")
        self.preferences.set_threshold(key, value)

    def sync_theme_cards(self, theme):
        for val, card in self.mode_cards.items():
            card.set_selected(val == theme)

    def sync_scale_controls(self, scale):
        if self.scale_slider.value() != scale:
            self.scale_slider.blockSignals(True)
            self.scale_slider.setValue(scale)
            self.scale_slider.blockSignals(False)
        self.scale_lbl.setText(f"{scale}%")
        self.preview_pct_lbl.setText(f"{scale}%")
        for val, btn in self.preset_buttons.items():
            btn.blockSignals(True)
            btn.setChecked(val == scale)
            btn.blockSignals(False)

    def update_threshold_live(self, key, reading, threshold):
        self.thresh_usage[key].setText(f"Current usage {fmt_pct(reading.usage)}")
        level = evaluate(reading, threshold)
        ico, txt = self.thresh_status[key]
        if level is Level.WARNING:
            ico.set_icon("warning", "warning")
            set_role(txt, "tone", "warning")
            txt.setText("Warning")
        elif level is Level.UNAVAILABLE:
            ico.set_icon("minus", "muted")
            set_role(txt, "tone", "muted")
            txt.setText("Unavailable")
        else:
            ico.set_icon("check", "accent")
            set_role(txt, "tone", "muted")
            txt.setText("Normal")


# ---------------------------------------------------------------------------
# 5. ABOUT (Project overview, technologies used, and privacy)
# ---------------------------------------------------------------------------
def build_about_card():
    card = panel()
    layout = column(card, 10, (22, 18, 22, 18))
    head = row(gap=12)
    head.addWidget(Icon("pulse", "accent_text", 21, 40, "good"))
    head.addWidget(label("System Monitor", 19, bold=True), 1)
    head.addWidget(label(f"Version {VERSION}", 12, "muted", mono=True))
    layout.addLayout(head)
    layout.addWidget(label(
        "A clean, lightweight desktop application for monitoring live CPU, memory, and disk performance "
        "and inspecting full hardware specifications in one place.",
        14, wrap=True,
    ))
    layout.addWidget(label(
        "Developed as part of the 5th Semester Software Construction & Development project.",
        13, "muted", wrap=True,
    ))
    return card


def build_tech_card():
    card = panel()
    layout = column(card, 6, (22, 18, 22, 18))
    layout.addWidget(label("Technologies & Libraries Used", 17, bold=True))
    layout.addSpacing(4)
    stack = [
        ("Python 3", "Core application language, data collection, and architecture."),
        ("PySide6 (Qt 6)", "Native cross-platform desktop UI framework, SVG icons, custom charts, and theming."),
        ("psutil", "Real-time CPU, RAM, swap, disk partition, uptime, and battery telemetry."),
        ("Windows CIM / WMI", "Detailed hardware inventory via PowerShell (motherboard, RAM modules, drives, GPU, BIOS)."),
        ("FastAPI & Pydantic", "Backend REST/WebSocket API structure, schema validation, and runtime settings contracts."),
        ("PyInstaller", "Packages the desktop app into a standalone Windows executable (MONITOR.exe)."),
        ("Manrope & IBM Plex Mono", "Custom bundled typography for clean readability and aligned metric values."),
    ]
    for idx, (name, desc) in enumerate(stack):
        if idx:
            layout.addWidget(panel("line"))
        item = row(gap=14)
        item.setContentsMargins(0, 8, 0, 8)
        nl = label(name, 13, bold=True)
        nl.setMinimumWidth(185)
        dl = label(desc, 13, "muted", wrap=True)
        item.addWidget(nl)
        item.addWidget(dl, 1)
        layout.addLayout(item)
    return card


class About(ScrollPage):
    def __init__(self):
        super().__init__()
        head = column(gap=4)
        head.addWidget(label("About", 30, bold=True))
        head.addWidget(label("Project overview, version, and the technologies used to build System Monitor.", 14, "muted"))
        self.content.addLayout(head)
        self.content.addWidget(build_about_card())
        self.content.addWidget(build_tech_card())

        privacy = panel()
        pl = column(privacy, 6, (22, 18, 22, 18))
        pl.addWidget(label("Local & Private by Design", 16, bold=True))
        pl.addWidget(label(
            "All CPU, RAM, disk, and hardware readings are collected directly on your computer and never sent to any external server.",
            13, "muted", wrap=True,
        ))
        self.content.addWidget(privacy)
        self.content.addStretch()
