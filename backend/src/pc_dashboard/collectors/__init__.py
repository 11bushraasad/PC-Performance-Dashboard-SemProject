"""System metric collector functions."""

from pc_dashboard.collectors.alerts import evaluate_warnings
from pc_dashboard.collectors.cpu import collect_cpu_metrics
from pc_dashboard.collectors.disk import collect_disk_metrics
from pc_dashboard.collectors.hardware import collect_hardware_details
from pc_dashboard.collectors.memory import collect_memory_metrics
from pc_dashboard.collectors.system import collect_battery_metrics, collect_system_info

__all__ = [
    "collect_battery_metrics",
    "collect_cpu_metrics",
    "collect_disk_metrics",
    "collect_hardware_details",
    "collect_memory_metrics",
    "collect_system_info",
    "evaluate_warnings",
]
