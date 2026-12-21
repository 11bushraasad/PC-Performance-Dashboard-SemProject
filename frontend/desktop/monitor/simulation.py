"""Deterministic demonstration source and non-blocking refresh scheduling."""

from typing import Protocol

from PySide6.QtCore import QObject, QTimer, Slot

from .readings import DataManager, Reading, Snapshot

PREVIEW_HISTORY = {
    "cpu": (28, 35, 30, 47, 38, 43, 33, 49, 42),
    "ram": (46, 48, 47, 51, 49, 52, 53, 51, 57.5),
    "disk": (54, 56, 55, 57, 56.5, 58, 59, 58, 310 / 512 * 100),
}


class ReadingProvider(Protocol):
    def read(self) -> Snapshot: ...


class MockProvider:
    def __init__(self):
        self.index = 0

    def read(self) -> Snapshot:
        frame = self.index % 12
        self.index += 1
        if not frame:
            return Snapshot(Reading(42), Reading.capacity(9.2, 16), Reading.capacity(310, 512))
        return Snapshot(
            Reading(83 if frame == 4 else 32 + (frame * 13 % 41), available=frame != 7),
            Reading.capacity(14.2 if frame == 5 else 8.5 + (frame * 7 % 35) / 10, 16, frame != 9),
            Reading.capacity(470 if frame == 6 else 310 + (frame * 11 % 37), 512, frame != 11),
        )


class UpdateService(QObject):
    def __init__(self, manager: DataManager, provider: ReadingProvider, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.provider = provider
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)

    @Slot()
    def refresh(self):
        self.manager.publish(self.provider.read())

    def configure(self, enabled: bool, seconds: int):
        if enabled:
            self.timer.start(seconds * 1000)
        else:
            self.timer.stop()
