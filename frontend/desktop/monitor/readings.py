"""Readings and signal-based ingress, independent of their producer."""

from dataclasses import dataclass, field, replace
from datetime import datetime
from math import isfinite
from typing import Any

from PySide6.QtCore import QObject, Signal, Slot

METRICS = ("cpu", "ram", "disk")


@dataclass(frozen=True)
class Reading:
    percent: float | None = None
    used: float | None = None
    total: float | None = None
    available: bool = True

    @classmethod
    def capacity(cls, used: float, total: float, available: bool = True):
        valid = isfinite(total) and isfinite(used) and 0 < total and 0 <= used <= total
        return cls(used / total * 100 if valid else None, used, total, available)

    @property
    def usage(self) -> float | None:
        value = self.percent
        return value if self.available and value is not None and isfinite(value) and 0 <= value <= 100 else None

    @property
    def has_capacity(self) -> bool:
        return (
            self.usage is not None and self.used is not None and self.total is not None
            and isfinite(self.used) and isfinite(self.total) and 0 < self.total and 0 <= self.used <= self.total
        )


@dataclass(frozen=True)
class Snapshot:
    cpu: Reading = Reading(available=False)
    ram: Reading = Reading(available=False)
    disk: Reading = Reading(available=False)
    timestamp: datetime | None = None
    details: dict[str, Any] = field(default_factory=dict)


class DataManager(QObject):
    updated = Signal(object, object)  # Snapshot, tuple of affected metric keys

    def __init__(self, parent=None):
        super().__init__(parent)
        self.snapshot = Snapshot()

    @Slot(object)
    def publish(self, snapshot: Snapshot):
        self.snapshot = replace(snapshot, timestamp=snapshot.timestamp or datetime.now().astimezone())
        self.updated.emit(self.snapshot, METRICS)

    def _update(self, metric: str, reading: Reading):
        self.snapshot = replace(self.snapshot, **{metric: reading}, timestamp=datetime.now().astimezone())
        self.updated.emit(self.snapshot, (metric,))

    @Slot(object)
    def update_cpu(self, reading: Reading):
        self._update("cpu", reading)

    @Slot(object)
    def update_ram(self, reading: Reading):
        self._update("ram", reading)

    @Slot(object)
    def update_disk(self, reading: Reading):
        self._update("disk", reading)
