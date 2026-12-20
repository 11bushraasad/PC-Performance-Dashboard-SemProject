"""Local desktop preferences; no readings are persisted."""

from PySide6.QtCore import QObject, QSettings, Signal

from .warnings import DEFAULT_THRESHOLDS


class Preferences(QObject):
    changed = Signal(str)
    THEMES = ("Dark", "Light", "System")

    def __init__(self, parent=None, store=None):
        super().__init__(parent)
        self.store = store if store is not None else QSettings()
        self.theme = self.store.value("appearance/theme", "Dark", type=str)
        if self.theme not in self.THEMES:
            self.theme = "Dark"
        self.auto = self.store.value("monitoring/auto", True, type=bool)
        self.interval = self._integer("monitoring/interval", 5, 2, 60)
        self.thresholds = {
            key: self._integer(f"monitoring/{key}", value, 1, 100)
            for key, value in DEFAULT_THRESHOLDS.items()
        }

    def _integer(self, key, default, minimum, maximum):
        try:
            return max(minimum, min(maximum, int(self.store.value(key, default))))
        except (ValueError, TypeError):
            return default

    def _set(self, key, value, group):
        self.store.setValue(key, value)
        self.changed.emit(group)

    def set_theme(self, value):
        if value in self.THEMES and value != self.theme:
            self.theme = value
            self._set("appearance/theme", value, "theme")

    def set_auto(self, value):
        if self.auto != value:
            self.auto = value
            self._set("monitoring/auto", value, "timing")

    def set_interval(self, value):
        value = max(2, min(60, value))
        if self.interval != value:
            self.interval = value
            self._set("monitoring/interval", value, "timing")

    def set_threshold(self, metric, value):
        value = max(1, min(100, value))
        if self.thresholds[metric] != value:
            self.thresholds[metric] = value
            self._set(f"monitoring/{metric}", value, "thresholds")
