"""Desktop window and presentation coordinator."""

from collections import deque
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QButtonGroup, QGridLayout, QMainWindow, QStackedWidget, QWidget

from . import VERSION
from .pages import About, Dashboard, Performance, Settings, column, row
from .preferences import Preferences
from .readings import DataManager, METRICS
from .simulation import MockProvider, PREVIEW_HISTORY, UpdateService
from .theme import resolve_theme, stylesheet, widget_palette
from .widgets import Icon, IconButton, Progress, ThemeChoice, Trend, icon_pixmap, label, panel, set_role

NAVIGATION = (
    ("overview", "Overview", "Monitor your system performance."),
    ("performance", "Performance", "Review your recent preview readings."),
    ("settings", "Settings", "Manage appearance and monitoring preferences."),
    ("about", "About", "Learn more about this desktop application."),
)
EVENT_NAMES = {"cpu": "CPU", "ram": "Memory", "disk": "Disk"}


class Sidebar(QWidget):
    def __init__(self):
        super().__init__()
        self.frame = panel("sidebar")
        column(self, 0).addWidget(self.frame)
        self.content = column(self.frame, 8, (14, 19, 14, 14))
        brand = row(gap=9)
        brand.addWidget(Icon("pulse", "accent", 23, 40, "good"))
        self.brand_text = QWidget()
        branding = column(self.brand_text, 0)
        branding.addWidget(label("MONITOR", 18, bold=True))
        branding.addWidget(label("SYSTEM CONSOLE", 12, "muted", mono=True))
        brand.addWidget(self.brand_text)
        brand.addStretch()
        self.content.addLayout(brand)
        self.content.addSpacing(19)
        self.menu_label = label("  WORKSPACE", 12, "muted", bold=True, mono=True)
        self.content.addWidget(self.menu_label)
        self.group = QButtonGroup(self)
        self.buttons = []
        for i, (icon, title, _) in enumerate(NAVIGATION):
            if i == 2:
                self.content.addSpacing(12)
                self.secondary_label = label("  APPLICATION", 12, "muted", bold=True, mono=True)
                self.content.addWidget(self.secondary_label)
            button = IconButton(title, icon, "nav", "muted")
            button.setCheckable(True)
            button.setAccessibleName(title)
            button.setToolTip(title)
            self.group.addButton(button, i)
            self.buttons.append(button)
            self.content.addWidget(button)
        self.content.addStretch()
        self.footer = panel("inner")
        footer = column(self.footer, 3, (10, 9, 10, 9))
        heading = row(gap=5)
        heading.addWidget(Icon("dot", "accent", 12))
        heading.addWidget(label("Preview mode", 14, bold=True), 1)
        footer.addLayout(heading)
        footer.addWidget(label("Simulated data only", 14, "muted"))
        version = label(f"DESKTOP BUILD  {VERSION}", 12, "muted", mono=True)
        self.content.addWidget(self.footer)
        self.content.addWidget(version)
        self.version = version
        self.compact = None
        self.set_compact(False)

    def set_compact(self, compact):
        if self.compact == compact:
            return
        self.compact = compact
        self.setFixedWidth(66 if compact else 208)
        inset = 11 if compact else 14
        self.content.setContentsMargins(inset, 19, inset, 14)
        for item in (self.brand_text, self.menu_label, self.secondary_label, self.footer, self.version):
            item.setVisible(not compact)
        for button, (_, title, _) in zip(self.buttons, NAVIGATION):
            button.setText("" if compact else title)
            set_role(button, "compact", compact)


class TopBar(QWidget):
    def __init__(self, theme):
        super().__init__()
        frame = panel("top")
        column(self, 0).addWidget(frame)
        self.grid = QGridLayout(frame)
        self.grid.setContentsMargins(32, 12, 32, 12)
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(7)
        self.heading = QWidget()
        heading = column(self.heading, 1)
        self.title = label("", 22, bold=True)
        self.subtitle = label("", 14, "muted", wrap=True)
        heading.addWidget(self.title)
        heading.addWidget(self.subtitle)
        self.actions = QWidget()
        toolbar = row(self.actions, 11)
        status = column(gap=1)
        status_heading = row(gap=4)
        status_heading.addWidget(Icon("dot", "accent", 13))
        status_heading.addWidget(label("Monitoring Preview Active", 14, "accent", bold=True))
        status_heading.addStretch()
        status.addLayout(status_heading)
        self.timestamp = label("Waiting for preview readings", 14, "muted", mono=True)
        status.addWidget(self.timestamp)
        toolbar.addLayout(status)
        toolbar.addSpacing(5)
        self.theme_choice = ThemeChoice(theme, compact=True)
        toolbar.addWidget(self.theme_choice)
        self.settings = IconButton("", "settings", "square", "muted")
        self.settings.setFixedWidth(44)
        self.settings.setAccessibleName("Open settings")
        self.settings.setToolTip("Open settings")
        toolbar.addWidget(self.settings)
        self.compact = None
        self.set_compact(False)

    def set_compact(self, compact):
        if self.compact == compact:
            return
        self.compact = compact
        for widget in (self.heading, self.actions):
            self.grid.removeWidget(widget)
        margin = 19 if compact else 32
        self.grid.setContentsMargins(margin, 12, margin, 12)
        self.grid.addWidget(self.heading, 0, 0)
        if compact:
            self.grid.addWidget(self.actions, 1, 0, alignment=Qt.AlignmentFlag.AlignLeft)
        else:
            self.grid.addWidget(self.actions, 0, 1, alignment=Qt.AlignmentFlag.AlignRight)
        self.grid.setColumnStretch(0, 1)

    def set_page(self, index):
        _, title, description = NAVIGATION[index]
        self.title.setText(title)
        self.subtitle.setText(description)


class MonitorWindow(QMainWindow):
    def __init__(self, preferences=None, provider=None):
        super().__init__()
        self.setWindowTitle("MONITOR — System Performance")
        self.setMinimumSize(560, 510)
        self.preferences = preferences if preferences is not None else Preferences(self)
        self.manager = DataManager(self)
        self.source = UpdateService(self.manager, provider if provider is not None else MockProvider(), self)
        seed = PREVIEW_HISTORY if provider is None else {}
        self.histories = {key: deque(seed.get(key, ())[:-1], maxlen=30) for key in METRICS}
        self.events = deque(maxlen=4)
        self.events.appendleft(("Dashboard initialized", datetime.now().astimezone()))

        self.shell = QWidget()
        self.shell.setObjectName("shell")
        self.setCentralWidget(self.shell)
        layout = row(self.shell, 0)
        self.sidebar = Sidebar()
        layout.addWidget(self.sidebar)
        workspace = QWidget()
        layout.addWidget(workspace, 1)
        content = column(workspace, 0)
        self.topbar = TopBar(self.preferences.theme)
        content.addWidget(self.topbar)
        self.stack = QStackedWidget()
        content.addWidget(self.stack, 1)
        self.dashboard = Dashboard()
        self.performance = Performance()
        self.settings = Settings(self.preferences)
        for page in (self.dashboard, self.performance, self.settings, About()):
            self.stack.addWidget(page)
        self.sidebar.group.idClicked.connect(self.navigate)
        self.topbar.settings.clicked.connect(lambda: self.navigate(2))
        self.topbar.theme_choice.currentIndexChanged.connect(
            lambda _: self.preferences.set_theme(self.topbar.theme_choice.currentData())
        )
        self.dashboard.refresh_requested.connect(self.source.refresh)
        self.performance.refresh_requested.connect(self.source.refresh)
        self.refresh_shortcut = QShortcut(QKeySequence("F5"), self)
        self.refresh_shortcut.activated.connect(self.source.refresh)
        self.preferences.changed.connect(self.preference_changed)
        QApplication.styleHints().colorSchemeChanged.connect(self.system_theme_changed)
        self.manager.updated.connect(self.receive_update)
        self.navigate(0)
        self.apply_theme()
        self.source.refresh()
        self.source.configure(self.preferences.auto, self.preferences.interval)
        self.resize(1280, 860)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.sidebar.set_compact(self.width() < 1000)
        self.topbar.set_compact(self.width() < 735)

    def navigate(self, index):
        if not 0 <= index < self.stack.count():
            return
        self.sidebar.buttons[index].setChecked(True)
        self.topbar.set_page(index)
        self.stack.setCurrentIndex(index)

    def apply_theme(self):
        tokens = resolve_theme(self.preferences.theme)
        self.setPalette(widget_palette(tokens))
        self.setStyleSheet(stylesheet(tokens))
        for kind in (Icon, IconButton, ThemeChoice, Trend, Progress):
            for widget in self.findChildren(kind):
                widget.apply_theme(tokens)
        self.setWindowIcon(QIcon(icon_pixmap("pulse", tokens["accent"], 32)))

    def system_theme_changed(self, _scheme):
        if self.preferences.theme == "System":
            self.apply_theme()

    def preference_changed(self, group):
        if group == "theme":
            self.topbar.theme_choice.sync(self.preferences.theme)
            self.settings.theme_choice.sync(self.preferences.theme)
            self.apply_theme()
        elif group == "timing":
            self.source.configure(self.preferences.auto, self.preferences.interval)
        elif group == "thresholds":
            self.render_metrics(self.manager.snapshot, METRICS)

    def render_metrics(self, snapshot, keys):
        for key in keys:
            reading = getattr(snapshot, key)
            history = self.histories[key]
            self.dashboard.render_metric(key, reading, self.preferences.thresholds[key], history)
            self.performance.render_metric(key, reading, history)

    def receive_update(self, snapshot, keys):
        for key in keys:
            usage = getattr(snapshot, key).usage
            self.histories[key].append(usage)
            event = "reading updated" if usage is not None else "reading unavailable"
            self.events.appendleft((f"{EVENT_NAMES[key]} {event}", snapshot.timestamp))
        self.render_metrics(snapshot, keys)
        self.topbar.timestamp.setText(f"Updated {snapshot.timestamp:%H:%M:%S}")
        self.dashboard.activity.render_events(self.events)
