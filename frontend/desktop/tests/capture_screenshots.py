"""Capture the actual Qt content. Run from the desktop directory with python -m."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from monitor.preferences import Preferences
from monitor.theme import load_fonts
from monitor.window import MonitorWindow


def main():
    app = QApplication([])
    app.setStyle("Fusion")
    load_fonts(app)
    output = Path(__file__).resolve().parents[1] / "screenshots"
    output.mkdir(exist_ok=True)
    with TemporaryDirectory() as temp:
        store = QSettings(str(Path(temp) / "capture.ini"), QSettings.Format.IniFormat)
        store.setValue("monitoring/auto", False)
        preferences = Preferences(store=store)
        window = MonitorWindow(preferences)
        window.show()
        for filename, theme, page, width, height in (
            ("dashboard-dark.png", "Dark", 0, 1280, 860),
            ("dashboard-light.png", "Light", 0, 1280, 860),
            ("settings-light.png", "Light", 3, 1280, 940),
        ):
            preferences.set_theme(theme)
            window.navigate(page)
            window.resize(width, height)
            app.processEvents()
            if not window.grab().save(str(output / filename)):
                raise RuntimeError(f"Could not save {filename}")
        window.close()


if __name__ == "__main__":
    main()
