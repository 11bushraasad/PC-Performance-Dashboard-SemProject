"""Threshold evaluation shared by all views."""

from enum import Enum

from .readings import Reading

DEFAULT_THRESHOLDS = {"cpu": 80, "ram": 85, "disk": 90}


class Level(Enum):
    NORMAL = "Normal"
    WARNING = "Warning"
    UNAVAILABLE = "Unavailable"


def evaluate(reading: Reading, threshold: int) -> Level:
    usage = reading.usage
    if usage is None:
        return Level.UNAVAILABLE
    return Level.WARNING if usage >= threshold else Level.NORMAL
