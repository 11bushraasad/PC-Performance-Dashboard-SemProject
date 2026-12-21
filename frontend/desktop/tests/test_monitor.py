import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QPalette
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from monitor.preferences import Preferences
from monitor.readings import DataManager, Reading
from monitor.simulation import MockProvider
from monitor.theme import DARK, LIGHT, load_fonts, resolve_theme
from monitor.warnings import Level, evaluate
from monitor.widgets import IconButton
from monitor.window import MonitorWindow


class ReadingTests(unittest.TestCase):
    def test_threshold_and_invalid_values(self):
        self.assertIs(evaluate(Reading(79.9), 80), Level.NORMAL)
        self.assertIs(evaluate(Reading(80), 80), Level.WARNING)
        self.assertIs(evaluate(Reading(0), 80), Level.NORMAL)
        for reading in (
            Reading(float("nan")),
            Reading(101),
            Reading(-1),
            Reading(42, available=False),
            Reading.capacity(9, 0),
            Reading.capacity(9, 8),
        ):
            self.assertIs(evaluate(reading, 80), Level.UNAVAILABLE)
        self.assertAlmostEqual(Reading.capacity(9.2, 16).usage, 57.5)

    def test_incremental_signal_preserves_other_readings(self):
        manager = DataManager()
        manager.publish(MockProvider().read())
        original = manager.snapshot
        for key in ("cpu", "ram", "disk"):
            with self.subTest(key=key):
                manager.publish(original)
                spy = QSignalSpy(manager.updated)
                getattr(manager, f"update_{key}")(Reading(available=False))
                self.assertEqual(spy.count(), 1)
                snapshot, keys = spy.at(0)
                self.assertEqual(keys, (key,))
                self.assertIsNone(getattr(snapshot, key).usage)
                for other in {"cpu", "ram", "disk"} - {key}:
                    self.assertIs(getattr(snapshot, other), getattr(original, other))


class QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        load_fonts(cls.app)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.settings_path = str(Path(self.directory.name) / "preferences.ini")
        self.store = QSettings(self.settings_path, QSettings.Format.IniFormat)
        self.store.setValue("monitoring/auto", False)
        self.prefs = Preferences(store=self.store)
        self.window = MonitorWindow(self.prefs, provider=MockProvider())
        self.addCleanup(self.window.close)
        self.window.show()
        self.app.processEvents()

    def click(self, widget):
        QTest.mouseClick(widget, Qt.MouseButton.LeftButton)
        self.app.processEvents()

    def test_dashboard_brand_navigation_and_unavailable_reading(self):
        cards = self.window.dashboard.cards
        self.assertEqual(
            [card.value.text() for card in cards.values()],
            ["42%", "57.5%", "60.5%"],
        )
        self.assertEqual(self.window.windowTitle(), "PC Performance Dashboard")
        self.assertEqual(
            self.window.sidebar.brand_text.text(),
            "PC Performance\nDashboard",
        )
        self.assertEqual(self.window.stack.count(), 5)
        self.assertEqual(self.window.settings.sub_stack.count(), 6)

        self.window.settings.thresh_sliders["cpu"].setValue(42)
        self.assertEqual(cards["cpu"].state_label.text(), "Warning (≥ 42%)")
        self.assertEqual(self.window.dashboard.status_rows["ram"].state_text.text(), "Normal")

        self.window.manager.update_ram(Reading(available=False))
        self.assertEqual(cards["ram"].value.text(), "Unavailable")
        self.assertEqual(
            self.window.dashboard.status_rows["ram"].state_text.text(),
            "Unavailable",
        )
        self.assertEqual(self.window.performance.summaries["ram"].text(), "Unavailable")
        self.assertEqual(cards["disk"].value.text(), "60.5%")

        expected_pages = ("Overview", "Performance", "System Details", "Settings", "About")
        for index, title in enumerate(expected_pages):
            self.click(self.window.sidebar.buttons[index])
            self.assertEqual(self.window.stack.currentIndex(), index)
            self.assertEqual(self.window.sidebar.buttons[index].accessibleName(), title)

    def test_refresh_and_monitoring_timer(self):
        updates = QSignalSpy(self.window.manager.updated)
        self.window.navigate(1)
        refresh = next(
            button
            for button in self.window.performance.findChildren(IconButton)
            if button.text() == "Refresh"
        )
        self.click(refresh)
        self.assertEqual(updates.count(), 1)
        self.assertNotEqual(self.window.dashboard.cards["cpu"].value.text(), "42%")

        self.window.navigate(3)
        self.window.settings.sub_stack.setCurrentIndex(3)
        self.window.settings.mon_interval_slider.setValue(1)
        self.window.settings.mon_auto.setChecked(True)
        self.assertTrue(self.window.source.timer.isActive())
        self.assertEqual(self.window.source.timer.interval(), 1000)
        QTest.qWait(1200)
        self.assertGreaterEqual(updates.count(), 2)
        self.window.settings.mon_auto.setChecked(False)
        self.assertFalse(self.window.source.timer.isActive())

    def test_desktop_warning_notification_only_repeats_after_recovery(self):
        with (
            patch.object(QSystemTrayIcon, "isSystemTrayAvailable", return_value=True),
            patch.object(QSystemTrayIcon, "supportsMessages", return_value=True),
            patch.object(QSystemTrayIcon, "showMessage") as show_message,
        ):
            self.window.manager.update_cpu(Reading(80))
            self.window.manager.update_cpu(Reading(85))
            self.assertEqual(show_message.call_count, 1)

            self.window.manager.update_cpu(Reading(79))
            self.window.manager.update_cpu(Reading(80))
            self.assertEqual(show_message.call_count, 2)

    def test_theme_text_scale_and_preferences_persist(self):
        for theme, expected in (("Light", LIGHT), ("Dark", DARK), ("System", resolve_theme("System"))):
            self.prefs.set_theme(theme)
            self.assertEqual(
                self.window.palette().color(QPalette.ColorRole.Window).name(),
                expected["bg"].lower(),
            )
            self.assertIs(self.window.dashboard.cards["ram"].progress.tokens, expected)

        brand = self.window.sidebar.brand_text
        self.prefs.set_text_scale(125)
        self.app.processEvents()
        line_widths = [
            brand.fontMetrics().horizontalAdvance(line)
            for line in brand.text().splitlines()
        ]
        self.assertLessEqual(max(line_widths), brand.width())

        self.store.sync()
        restored = Preferences(
            store=QSettings(self.settings_path, QSettings.Format.IniFormat)
        )
        self.assertEqual(restored.theme, "System")
        self.assertEqual(restored.text_scale, 125)

    def test_responsive_layout_and_render(self):
        for width, columns in ((1280, 3), (820, 2), (620, 1)):
            with self.subTest(width=width):
                self.window.resize(width, 660)
                self.app.processEvents()
                page = self.window.dashboard
                self.assertEqual(page.card_grid.cols, columns)
                self.assertEqual(page.horizontalScrollBar().maximum(), 0)
                self.assertLessEqual(page.body.width(), page.viewport().width())
                self.assertFalse(self.window.grab().isNull())

        self.window.dashboard.reflow(500)
        self.assertEqual(self.window.dashboard.card_grid.cols, 1)
        self.assertEqual(self.window.sidebar.buttons[0].text(), "")
        self.assertEqual(self.window.sidebar.buttons[0].accessibleName(), "Overview")


if __name__ == "__main__":
    unittest.main()
