"""Qt dashboard, performance, settings, and about views."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractSpinBox, QCheckBox, QGridLayout, QHBoxLayout, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

from . import VERSION
from .readings import METRICS
from .theme import text_font
from .warnings import Level, evaluate
from .widgets import Icon, IconButton, Progress, ThemeChoice, Trend, label, panel, set_role

METRIC_INFO = {
    "cpu": ("Processor Usage", "CPU Status", "High CPU Usage", "Processor load is within the configured limit."),
    "ram": ("Memory Usage", "Memory Status", "High Memory Usage", "Memory use is within the configured limit."),
    "disk": ("Disk Storage", "Storage Status", "High Storage Usage", "Disk usage is within the configured limit."),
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


def title_block(kicker, title, subtitle):
    outer = QWidget()
    layout = column(outer, 4)
    layout.addWidget(label(kicker, 12, "accent", bold=True, mono=True))
    layout.addWidget(label(title, 34, bold=True, wrap=True))
    layout.addWidget(label(subtitle, 14, "muted", wrap=True))
    return outer


class ScrollPage(QScrollArea):
    resized = Signal(int)

    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body = QWidget()
        self.body.setObjectName("pageBody")
        self.body.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.content = column(self.body, 22, (32, 25, 32, 27))
        self.setWidget(self.body)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.resized.emit(self.viewport().width())


class Reflow(QWidget):
    def __init__(self, items):
        super().__init__()
        self.items = items
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(14)
        self.cols = 0
        self.arrange(3)

    def arrange(self, cols):
        if self.cols == cols:
            return
        self.cols = cols
        for i in range(len(self.items)):
            self.grid.setColumnStretch(i, int(i < cols))
        for i, widget in enumerate(self.items):
            self.grid.removeWidget(widget)
            self.grid.addWidget(widget, i // cols, i % cols)


class MetricCard(QWidget):
    def __init__(self, key):
        super().__init__()
        self.key = key
        frame = panel()
        column(self, 0).addWidget(frame)
        layout = column(frame, 10, (17, 15, 17, 15))
        heading = row()
        heading.addWidget(Icon(key, key, 20, 38, key))
        heading.addWidget(label(METRIC_INFO[key][0], 15, bold=True, wrap=True), 1)
        layout.addLayout(heading)
        figures = row(gap=8)
        self.value = label("", 36, bold=True, mono=True)
        self.trend = Trend(key)
        figures.addWidget(self.value)
        figures.addWidget(self.trend, 1)
        layout.addLayout(figures)
        self.progress = Progress(key)
        layout.addWidget(self.progress)
        details = row(gap=6)
        self.details = []
        for field in (("Reading", "Source", "Warning at") if key == "cpu" else ("Used", "Total", "Available")):
            pair = column(gap=2)
            pair.addWidget(label(field, 14, "muted"))
            value = label("", 14, mono=True)
            pair.addWidget(value)
            details.addLayout(pair, 1)
            self.details.append(value)
        layout.addLayout(details)
        layout.addWidget(panel("line"))
        status = row(gap=6)
        self.state_icon = Icon("dot", "accent", 14)
        self.state = label("", 14, bold=True, wrap=True)
        status.addWidget(self.state_icon, alignment=Qt.AlignmentFlag.AlignTop)
        status.addWidget(self.state, 1)
        layout.addLayout(status)

    def render_reading(self, reading, threshold, history):
        self.trend.set_history(history)
        level = evaluate(reading, threshold)
        usage = reading.usage
        self.value.setFont(text_font(20 if usage is None else 36, QFont.Weight.DemiBold, True))
        self.value.setText("Unavailable" if usage is None else f"{usage:.1f}".removesuffix(".0") + "%")
        self.progress.set_value(usage, level)
        if self.key == "cpu":
            details = ("Load" if usage is not None else "—", "Mock", f"{threshold}%")
        elif reading.has_capacity:
            details = tuple(f"{quantity:g} GB" for quantity in (reading.used, reading.total, reading.total - reading.used))
        else:
            details = ("—", "—", "—")
        for field, value in zip(self.details, details):
            field.setText(value)
        tone, icon, text = {
            Level.NORMAL: ("accent", "check", "Normal"),
            Level.WARNING: ("warning", "warning", METRIC_INFO[self.key][2]),
            Level.UNAVAILABLE: ("muted", "minus", "Reading not available"),
        }[level]
        self.state_icon.set_icon(icon, tone)
        set_role(self.state, "tone", tone)
        self.state.setText(text)


class Insight(QWidget):
    def __init__(self, key):
        super().__init__()
        self.key = key
        frame = panel()
        column(self, 0).addWidget(frame)
        layout = column(frame, 6, (14, 12, 14, 12))
        heading = row(gap=8)
        self.icon = Icon("check", "accent", 16, 28, "good")
        heading.addWidget(self.icon)
        heading.addWidget(label(METRIC_INFO[key][1], 14, bold=True, wrap=True), 1)
        self.state = label("", 12, bold=True, mono=True)
        heading.addWidget(self.state)
        layout.addLayout(heading)
        self.message = label("", 14, "muted", wrap=True)
        layout.addWidget(self.message)
        layout.addStretch()

    def render_reading(self, reading, threshold):
        level = evaluate(reading, threshold)
        tone, name, chip, message = {
            Level.NORMAL: ("accent", "check", "good", METRIC_INFO[self.key][3]),
            Level.WARNING: ("warning", "warning", "warning", (
                f"Used storage is at or above {threshold}% of capacity." if self.key == "disk"
                else f"Usage meets or exceeds the {threshold}% warning threshold."
            )),
            Level.UNAVAILABLE: ("muted", "minus", "muted", "No valid reading was supplied for this resource."),
        }[level]
        self.icon.set_icon(name, tone)
        set_role(self.icon, "chip", chip)
        set_role(self.state, "tone", tone)
        self.state.setText(level.value.upper())
        self.message.setText(message)


class Activity(QWidget):
    def __init__(self):
        super().__init__()
        layout = column(self, 9)
        layout.addLayout(section_heading("Monitoring Activity", "SIMULATED EVENTS"))
        frame = panel()
        layout.addWidget(frame)
        events = column(frame, 0, (14, 3, 14, 3))
        self.rows = []
        for i in range(4):
            if i:
                events.addWidget(panel("line"))
            entry = QWidget()
            entry.setMinimumHeight(33)
            entry_row = row(entry, 9)
            entry_row.addWidget(Icon("dot", "accent" if i == 0 else "muted", 11))
            name = label("", 14, wrap=True)
            time = label("", 14, "muted", mono=True)
            entry_row.addWidget(name, 1)
            entry_row.addWidget(time)
            events.addWidget(entry)
            self.rows.append((name, time))

    def render_events(self, events):
        for (name, time), (title, stamp) in zip(self.rows, events):
            name.setText(title)
            time.setText(stamp.strftime("%H:%M:%S"))


def section_heading(title, note):
    heading = row()
    heading.addWidget(label(title, 19, bold=True, wrap=True), 1)
    heading.addWidget(label(note, 12, "muted", mono=True))
    return heading


class Dashboard(ScrollPage):
    refresh_requested = Signal()

    def __init__(self):
        super().__init__()
        intro = row()
        intro.addWidget(title_block("WORKSPACE / MONITORING", "System Overview", "Your system performance at a glance."), 1)
        tools = column(gap=6)
        version = label(f"VERSION {VERSION}", 12, "muted", mono=True)
        version.setAlignment(Qt.AlignmentFlag.AlignRight)
        tools.addWidget(version)
        refresh = IconButton("Refresh", "refresh", "primary", "white")
        refresh.clicked.connect(self.refresh_requested)
        tools.addWidget(refresh)
        intro.addLayout(tools)
        self.content.addLayout(intro)
        self.cards = {key: MetricCard(key) for key in METRICS}
        self.card_grid = Reflow(list(self.cards.values()))
        metrics = column(gap=9)
        metrics.addLayout(section_heading("Resource utilization", "01–03 / PREVIEW"))
        metrics.addWidget(self.card_grid)
        self.content.addLayout(metrics)
        self.insights = {key: Insight(key) for key in METRICS}
        self.insight_grid = Reflow(list(self.insights.values()))
        insights = column(gap=9)
        insights.addLayout(section_heading("Performance Insights", "THRESHOLD CHECK"))
        insights.addWidget(self.insight_grid)
        self.content.addLayout(insights)
        self.activity = Activity()
        self.content.addWidget(self.activity)
        self.content.addStretch()
        self.resized.connect(self.reflow)

    def reflow(self, width):
        cols = 3 if width >= 936 else 2 if width >= 625 else 1
        self.card_grid.arrange(cols)
        self.insight_grid.arrange(cols)
        margin = 32 if width >= 760 else 19
        self.content.setContentsMargins(margin, 25, margin, 27)

    def render_metric(self, key, reading, threshold, history):
        self.cards[key].render_reading(reading, threshold, history)
        self.insights[key].render_reading(reading, threshold)


class Performance(ScrollPage):
    refresh_requested = Signal()

    def __init__(self):
        super().__init__()
        intro = row()
        intro.addWidget(title_block("WORKSPACE / HISTORY", "Performance", "Explore recent simulated readings for each resource."), 1)
        refresh = IconButton("Refresh", "refresh", "primary", "white")
        refresh.clicked.connect(self.refresh_requested)
        intro.addWidget(refresh)
        self.content.addLayout(intro)
        self.charts, self.summaries = {}, {}
        for key in METRICS:
            graph = panel()
            layout = column(graph, 10, (17, 15, 17, 12))
            heading = row()
            heading.addWidget(Icon(key, key, 19, 36, key))
            heading.addWidget(label(METRIC_INFO[key][0], 16, bold=True, wrap=True), 1)
            self.summaries[key] = label("", 14, "muted", mono=True, wrap=True)
            heading.addWidget(self.summaries[key])
            layout.addLayout(heading)
            self.charts[key] = Trend(key, large=True)
            layout.addWidget(self.charts[key])
            axis = row()
            axis.addWidget(label("Oldest sample", 12, "muted", mono=True))
            axis.addStretch()
            axis.addWidget(label("Latest sample", 12, "muted", mono=True))
            layout.addLayout(axis)
            self.content.addWidget(graph)
        self.content.addStretch()

    def render_metric(self, key, reading, history):
        self.charts[key].set_history(history)
        usage = reading.usage
        self.summaries[key].setText("Unavailable" if usage is None else f"Latest  {usage:.1f}%")


def about_panel():
    card = panel()
    layout = column(card, 9, (18, 16, 18, 16))
    heading = row()
    heading.addWidget(Icon("pulse", "accent", 21, 39, "good"))
    heading.addWidget(label("MONITOR", 19, bold=True), 1)
    heading.addWidget(label(f"VERSION {VERSION}", 12, "muted", mono=True))
    layout.addLayout(heading)
    layout.addWidget(label("A native desktop workspace for previewing processor, memory, and storage usage.", 14, wrap=True))
    layout.addWidget(label("Built with Python + PySide6. All readings and activity are simulated on this device.", 14, "muted", wrap=True))
    return card


def setting_row(title, detail, widget):
    wrapper = QWidget()
    layout = row(wrapper, 14)
    text = column(gap=3)
    text.addWidget(label(title, 14, bold=True, wrap=True))
    text.addWidget(label(detail, 14, "muted", wrap=True))
    if isinstance(widget, Stepper):
        widget.describe(title)
    else:
        widget.setAccessibleName(title)
    layout.addLayout(text, 1)
    layout.addWidget(widget)
    return wrapper


class Stepper(QWidget):
    def __init__(self, minimum, maximum, value, suffix):
        super().__init__()
        layout = row(self, 4)
        self.field = QSpinBox()
        self.field.setRange(minimum, maximum)
        self.field.setValue(value)
        self.field.setSuffix(suffix)
        self.field.setFixedWidth(73)
        self.field.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.field.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.field.setKeyboardTracking(False)
        self.minus = IconButton("", "minus", "square", "muted")
        self.plus = IconButton("", "plus", "square", "muted")
        for button, action in ((self.minus, self.field.stepDown), (self.plus, self.field.stepUp)):
            button.setFixedWidth(44)
            button.setAutoRepeat(True)
            button.clicked.connect(action)
        for widget in (self.field, self.minus, self.plus):
            layout.addWidget(widget)

    def describe(self, title):
        self.field.setAccessibleName(title)
        self.minus.setAccessibleName(f"Decrease {title.lower()}")
        self.plus.setAccessibleName(f"Increase {title.lower()}")


class Settings(ScrollPage):
    def __init__(self, preferences):
        super().__init__()
        self.content.addWidget(title_block("PREFERENCES / LOCAL", "Settings", "Customize appearance and preview monitoring behavior."))
        appearance = panel()
        layout = column(appearance, 10, (18, 16, 18, 16))
        layout.addWidget(label("Appearance", 19, bold=True))
        self.theme_choice = ThemeChoice(preferences.theme)
        self.theme_choice.currentIndexChanged.connect(lambda _: preferences.set_theme(self.theme_choice.currentData()))
        layout.addWidget(setting_row("Interface theme", "Choose a theme or follow your operating system.", self.theme_choice))
        self.content.addWidget(appearance)

        monitoring = panel()
        layout = column(monitoring, 10, (18, 16, 18, 16))
        layout.addWidget(label("Monitoring", 19, bold=True))
        self.automatic = QCheckBox("Enabled")
        self.automatic.setChecked(preferences.auto)
        self.automatic.toggled.connect(preferences.set_auto)
        layout.addWidget(setting_row("Automatic updates", "Automatically advance the simulated readings.", self.automatic))
        self.interval = Stepper(2, 60, preferences.interval, " s")
        self.interval.field.valueChanged.connect(preferences.set_interval)
        layout.addWidget(setting_row("Refresh interval", "Time between automatic updates (2–60 seconds).", self.interval))
        self.thresholds = {}
        for key, name in zip(METRICS, ("CPU", "Memory", "Disk")):
            layout.addWidget(panel("line"))
            spin = Stepper(1, 100, preferences.thresholds[key], "%")
            spin.field.valueChanged.connect(lambda value, metric=key: preferences.set_threshold(metric, value))
            self.thresholds[key] = spin
            layout.addWidget(setting_row(f"{name} warning threshold", "Warn at or above this usage percentage.", spin))
        self.content.addWidget(monitoring)
        self.content.addWidget(label("About", 19, bold=True))
        self.content.addWidget(about_panel())
        self.content.addStretch()
        self.resized.connect(lambda width: self.content.setContentsMargins(32 if width >= 750 else 17, 25, 32 if width >= 750 else 17, 27))


class About(ScrollPage):
    def __init__(self):
        super().__init__()
        self.content.addWidget(title_block("APPLICATION / INFORMATION", "About", "Get to know MONITOR and its preview environment."))
        self.content.addWidget(about_panel())
        preview = panel()
        layout = column(preview, 8, (18, 16, 18, 16))
        layout.addWidget(label("About preview mode", 19, bold=True))
        layout.addWidget(label("This version does not read hardware or connect to a monitoring service. The preview includes normal, warning, and unavailable states so you can explore the interface without real system data.", 14, "muted", wrap=True))
        self.content.addWidget(preview)
        self.content.addStretch()
