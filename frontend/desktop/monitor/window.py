"""Desktop window and presentation coordinator."""

import logging
from collections import deque

from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QMainWindow, QSlider, QStackedWidget,
    QSystemTrayIcon, QWidget,
)

from .pages import About, Dashboard, Performance, Settings, SystemDetails, column, row
from .preferences import Preferences
from .readings import DataManager, METRICS
from .simulation import MockProvider, PREVIEW_HISTORY, UpdateService
from .theme import resolve_theme, set_text_scale, stylesheet, widget_palette
from .widgets import Icon, IconButton, Progress, ScaledLabel, ThemeChoice, Trend, icon_pixmap, label, panel, set_role
from .warnings import Level, evaluate

LOGGER = logging.getLogger(__name__)
NAVIGATION = (
    ("overview", "Overview"),
    ("performance", "Performance"),
    ("system", "System Details"),
    ("settings", "Settings"),
    ("about", "About"),
)


class Sidebar(QWidget):
    def __init__(self, live_mode=False):
        super().__init__()
        self.frame = panel("sidebar")
        column(self, 0).addWidget(self.frame)
        self.content = column(self.frame, 6, (14, 22, 14, 16))

        brand = column(gap=6)
        brand.addWidget(Icon("pulse", "accent_text", 20, 36, "good"))
        self.brand_text = label("PC Performance\nDashboard", 11, bold=True, wrap=True)
        brand.addWidget(self.brand_text)
        self.content.addLayout(brand)
        self.content.addSpacing(22)

        self.group = QButtonGroup(self)
        self.buttons = []
        for i, (icon, title) in enumerate(NAVIGATION):
            button = IconButton(title, icon, "nav", "muted")
            button.setCheckable(True)
            button.setAccessibleName(title)
            button.setToolTip(title)
            self.group.addButton(button, i)
            self.buttons.append(button)
            self.content.addWidget(button)

        self.content.addStretch()

        footer = row(gap=7)
        footer.setContentsMargins(6, 4, 6, 2)
        self.status_dot = Icon("dot", "accent", 10)
        self.status_label = label("Local system data" if live_mode else "Simulated data", 12, "muted")
        footer.addWidget(self.status_dot)
        footer.addWidget(self.status_label, 1)
        self.footer_widget = QWidget()
        self.footer_widget.setLayout(footer)
        self.content.addWidget(self.footer_widget)

        self.compact = None
        self.set_compact(False)

    def set_compact(self, compact):
        if self.compact == compact:
            return
        self.compact = compact
        self.setFixedWidth(68 if compact else 224)
        inset = 10 if compact else 14
        self.content.setContentsMargins(inset, 22, inset, 16)
        self.brand_text.setVisible(not compact)
        self.footer_widget.setVisible(not compact)
        for button, (_, title) in zip(self.buttons, NAVIGATION):
            button.setText("" if compact else title)
            set_role(button, "compact", compact)


class MonitorWindow(QMainWindow):
    def __init__(self, preferences=None, provider=None, details_loader=None):
        super().__init__()
        self.setWindowTitle("PC Performance Dashboard")
        self.setMinimumSize(620, 500)
        self.preferences = preferences if preferences is not None else Preferences(self)
        set_text_scale(self.preferences.text_scale)

        self.manager = DataManager(self)
        self.source = UpdateService(self.manager, provider if provider is not None else MockProvider(), self)
        seed = PREVIEW_HISTORY if provider is None else {}
        self.histories = {key: deque(seed.get(key, ())[:-1], maxlen=40) for key in METRICS}
        self.warning_states = {key: Level.NORMAL for key in METRICS}

        self.shell = QWidget()
        self.shell.setObjectName("shell")
        self.setCentralWidget(self.shell)
        layout = row(self.shell, 0)

        self.sidebar = Sidebar(live_mode=provider is not None)
        layout.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)

        self.dashboard = Dashboard()
        self.performance = Performance()
        self.system_details = SystemDetails(details_loader=details_loader)
        self.settings = Settings(self.preferences)
        self.about = About()
        for page in (self.dashboard, self.performance, self.system_details, self.settings, self.about):
            self.stack.addWidget(page)

        self.sidebar.group.idClicked.connect(self.navigate)
        self.dashboard.refresh_requested.connect(self.source.refresh)
        self.performance.refresh_requested.connect(self.source.refresh)
        self.settings.refresh_requested.connect(self.source.refresh)

        self.refresh_shortcut = QShortcut(QKeySequence("F5"), self)
        self.refresh_shortcut.activated.connect(self.source.refresh)

        self.preferences.changed.connect(self.preference_changed)
        QApplication.styleHints().colorSchemeChanged.connect(self.system_theme_changed)
        self.manager.updated.connect(self.receive_update)

        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setToolTip("PC Performance Dashboard")

        self.navigate(0)
        self.apply_theme()
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon.show()
        self.apply_scale()
        self.source.refresh()
        self.source.configure(self.preferences.auto, self.preferences.interval)
        self.resize(1120, 740)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.sidebar.set_compact(self.width() < 860)

    def navigate(self, index):
        if not 0 <= index < self.stack.count():
            return
        self.sidebar.buttons[index].setChecked(True)
        if index == 2:
            self.system_details.ensure_loaded()
        elif index == 3:
            self.settings.show_hub()
        self.stack.setCurrentIndex(index)

    def apply_theme(self):
        tokens = resolve_theme(self.preferences.theme)
        self.setPalette(widget_palette(tokens))
        self.setStyleSheet(stylesheet(tokens))
        for kind in (Icon, IconButton, ThemeChoice, Trend, Progress):
            for widget in self.findChildren(kind):
                widget.apply_theme(tokens)
        icon = QIcon(icon_pixmap("pulse", tokens["accent"], 32))
        self.setWindowIcon(icon)
        if hasattr(self, "tray_icon"):
            self.tray_icon.setIcon(icon)

    def apply_scale(self):
        set_text_scale(self.preferences.text_scale)
        for widget in self.findChildren(ScaledLabel):
            widget.apply_scale()
        for widget in self.findChildren(IconButton):
            widget.apply_scale()
        for widget in self.findChildren(QSlider):
            widget.update()

    def system_theme_changed(self, _scheme):
        if self.preferences.theme == "System":
            self.apply_theme()

    def preference_changed(self, group):
        if group == "theme":
            self.settings.sync_theme_cards(self.preferences.theme)
            self.apply_theme()
        elif group == "scale":
            self.settings.sync_scale_controls(self.preferences.text_scale)
            self.apply_scale()
        elif group == "timing":
            self.source.configure(self.preferences.auto, self.preferences.interval)
        elif group == "thresholds":
            self.render_metrics(self.manager.snapshot, METRICS)

    def render_metrics(self, snapshot, keys):
        details = getattr(snapshot, "details", {}) or {}
        for key in keys:
            reading = getattr(snapshot, key)
            history = self.histories[key]
            threshold = self.preferences.thresholds[key]
            level = evaluate(reading, threshold)
            if level is Level.WARNING and self.warning_states[key] is not Level.WARNING:
                self.show_warning_notification(key, reading.usage, threshold)
            self.warning_states[key] = level
            self.dashboard.render_metric(key, reading, threshold, history)
            self.performance.render_metric(key, reading, history, threshold, details)
            self.settings.update_threshold_live(key, reading, threshold)

    def show_warning_notification(self, key, usage, threshold):
        if not QSystemTrayIcon.isSystemTrayAvailable() or not self.tray_icon.supportsMessages():
            LOGGER.warning("Desktop notifications are unavailable; cannot report %s usage.", key)
            return

        metric_name = {"cpu": "CPU", "ram": "RAM", "disk": "Disk"}[key]
        self.tray_icon.showMessage(
            "Performance warning",
            f"{metric_name} usage reached {usage:.1f}% (threshold: {threshold}%).",
            QSystemTrayIcon.MessageIcon.Warning,
            5000,
        )

    def receive_update(self, snapshot, keys):
        for key in keys:
            usage = getattr(snapshot, key).usage
            self.histories[key].append(usage)
        self.render_metrics(snapshot, keys)
