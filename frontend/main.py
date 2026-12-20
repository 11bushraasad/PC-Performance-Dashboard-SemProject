import sys

from PySide6.QtWidgets import QApplication

from monitor import VERSION
from monitor.theme import load_fonts
from monitor.window import MonitorWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("MONITOR")
    app.setOrganizationName("Monitor Preview")
    app.setApplicationVersion(VERSION)
    app.setStyle("Fusion")
    load_fonts(app)
    window = MonitorWindow()
    available = window.screen().availableGeometry()
    window.resize(min(window.width(), available.width() - 32), min(window.height(), available.height() - 64))
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
