"""Desktop launcher connecting the PC Performance Dashboard backend to the PySide6 frontend.

Runs in a native desktop window using the real local collectors from `backend/src/pc_dashboard/`
and the PySide6 UI from `frontend/desktop/`.
No separate server or terminal is needed when running the desktop app or packaged .exe.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sys


def _configure_import_paths() -> None:
    """Ensure backend and frontend packages are importable from source or PyInstaller."""
    if getattr(sys, "frozen", False):
        return  # PyInstaller bundles all modules directly.

    repo_root = Path(__file__).resolve().parent
    backend_src = repo_root / "backend" / "src"
    frontend_root = repo_root / "frontend" / "desktop"

    for path in (backend_src, frontend_root):
        path_str = str(path)
        if path.exists() and path_str not in sys.path:
            sys.path.insert(0, path_str)


_configure_import_paths()

from PySide6.QtWidgets import QApplication  # noqa: E402

from monitor import VERSION  # noqa: E402
from monitor.readings import Reading, Snapshot  # noqa: E402
from monitor.theme import load_fonts  # noqa: E402
from monitor.window import MonitorWindow  # noqa: E402
from pc_dashboard.collectors import (  # noqa: E402
    collect_cpu_metrics,
    collect_disk_metrics,
    collect_hardware_details,
    collect_memory_metrics,
)


class BackendReadingProvider:
    """Adapter that supplies real local system metrics and details to MonitorWindow."""

    def read(self) -> Snapshot:
        """Collect CPU, RAM, Disk, and subsystem details via defensive backend collectors."""
        cpu_metrics = collect_cpu_metrics(sample_interval=0.0)
        memory_metrics = collect_memory_metrics()
        disk_metrics = collect_disk_metrics()

        if cpu_metrics.status == "available" and cpu_metrics.usage_percent is not None:
            cpu_reading = Reading(percent=cpu_metrics.usage_percent, available=True)
        else:
            cpu_reading = Reading(available=False)

        if (
            memory_metrics.status == "available"
            and memory_metrics.used_gb is not None
            and memory_metrics.total_gb is not None
        ):
            ram_reading = Reading.capacity(
                used=memory_metrics.used_gb,
                total=memory_metrics.total_gb,
                available=True,
            )
        else:
            ram_reading = Reading(available=False)

        if (
            disk_metrics.status == "available"
            and disk_metrics.used_gb is not None
            and disk_metrics.total_gb is not None
        ):
            disk_reading = Reading.capacity(
                used=disk_metrics.used_gb,
                total=disk_metrics.total_gb,
                available=True,
            )
        else:
            disk_reading = Reading(available=False)

        details = {
            "cpu_per_core": cpu_metrics.per_core_percent,
            "cpu_freq_mhz": cpu_metrics.frequency_mhz,
            "cpu_max_freq_mhz": cpu_metrics.max_frequency_mhz,
            "cpu_physical_cores": cpu_metrics.physical_cores,
            "cpu_logical_cores": cpu_metrics.logical_cores,
            "swap_used_gb": memory_metrics.swap_used_gb,
            "swap_total_gb": memory_metrics.swap_total_gb,
            "partitions": [p.model_dump() for p in disk_metrics.partitions],
        }

        return Snapshot(
            cpu=cpu_reading,
            ram=ram_reading,
            disk=disk_reading,
            timestamp=datetime.now().astimezone(),
            details=details,
        )


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("System Monitor")
    app.setOrganizationName("PC Performance Dashboard")
    app.setApplicationVersion(VERSION)
    app.setStyle("Fusion")
    load_fonts(app)

    window = MonitorWindow(
        provider=BackendReadingProvider(),
        details_loader=collect_hardware_details,
    )

    available = window.screen().availableGeometry()
    window.resize(
        min(window.width(), available.width() - 32),
        min(window.height(), available.height() - 64),
    )
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
