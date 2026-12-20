import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QPalette
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication

from monitor.preferences import Preferences
from monitor.readings import DataManager, Reading
from monitor.simulation import MockProvider
from monitor.theme import DARK, LIGHT, load_fonts, resolve_theme
from monitor.warnings import Level, evaluate
from monitor.window import MonitorWindow


class ReadingTests(unittest.TestCase):
    def test_threshold_and_invalid_values(self):
        self.assertIs(evaluate(Reading(79.9), 80), Level.NORMAL)
        self.assertIs(evaluate(Reading(80), 80), Level.WARNING)
        self.assertIs(evaluate(Reading(0), 80), Level.NORMAL)
        for reading in (Reading(float("nan")), Reading(101), Reading(-1),
                        Reading(42, available=False), Reading.capacity(9, 0), Reading.capacity(9, 8)):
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
        self.window = MonitorWindow(self.prefs)
        self.addCleanup(self.window.close)
        self.window.show()
        self.app.processEvents()

    def click(self, widget):
        QTest.mouseClick(widget, Qt.MouseButton.LeftButton)
        self.app.processEvents()

    def test_dashboard_and_independent_threshold_controls(self):
        cards = self.window.dashboard.cards
        self.assertEqual([card.value.text() for card in cards.values()], ["42%", "57.5%", "60.5%"])
        self.assertTrue(self.window.topbar.timestamp.text().startswith("Updated "))
        self.click(self.window.topbar.settings)
        self.assertEqual(self.window.stack.currentIndex(), 2)
        self.window.settings.thresholds["cpu"].field.setValue(42)
        self.assertEqual(cards["cpu"].state.text(), "High CPU Usage")
        self.assertEqual(cards["ram"].state.text(), "Normal")
        self.window.manager.update_ram(Reading(57.5, available=False))
        self.assertEqual(cards["ram"].value.text(), "Unavailable")
        self.assertEqual(cards["ram"].state.text(), "Reading not available")
        self.assertEqual(cards["disk"].value.text(), "60.5%")
        self.assertEqual(self.window.performance.summaries["ram"].text(), "Unavailable")
        self.click(self.window.sidebar.buttons[1])
        self.assertEqual(self.window.topbar.title.text(), "Performance")
        self.click(self.window.sidebar.buttons[3])
        self.assertEqual(self.window.topbar.title.text(), "About")

    def test_refresh_button_timer_and_pause(self):
        updates = QSignalSpy(self.window.manager.updated)
        refresh = next(btn for btn in self.window.dashboard.findChildren(type(self.window.topbar.settings))
                       if btn.text() == "Refresh")
        self.click(refresh)
        self.assertEqual(updates.count(), 1)
        self.assertNotEqual(self.window.dashboard.cards["cpu"].value.text(), "42%")
        self.click(self.window.topbar.settings)
        self.window.settings.interval.field.setValue(2)
        self.click(self.window.settings.automatic)
        self.assertTrue(self.window.source.timer.isActive())
        self.assertEqual(self.window.source.timer.interval(), 2000)
        QTest.qWait(2300)
        self.assertGreaterEqual(updates.count(), 2)
        self.click(self.window.settings.automatic)
        self.assertFalse(self.window.source.timer.isActive())

    def test_theme_controls_sync_and_persist(self):
        choices = self.window.topbar.theme_choice, self.window.settings.theme_choice
        for choice, theme, expected in (
            (choices[0], "Light", LIGHT),
            (choices[1], "Dark", DARK),
            (choices[0], "System", resolve_theme("System")),
        ):
            choice.setCurrentIndex(choice.findData(theme))
            self.assertEqual([control.currentData() for control in choices], [theme, theme])
            self.assertEqual(self.window.palette().color(QPalette.ColorRole.Window).name(), expected["bg"].lower())
            self.assertIs(self.window.dashboard.cards["ram"].trend.tokens, expected)
        self.store.sync()
        self.assertEqual(Preferences(store=QSettings(self.settings_path, QSettings.Format.IniFormat)).theme, "System")

    def test_responsive_layout_and_render(self):
        for width, columns in ((1280, 3), (820, 2), (560, 1)):
            with self.subTest(width=width):
                self.window.resize(width, 660)
                self.app.processEvents()
                page = self.window.dashboard
                self.assertEqual(page.card_grid.cols, columns)
                self.assertEqual(page.horizontalScrollBar().maximum(), 0)
                self.assertLessEqual(page.body.width(), page.viewport().width())
                self.assertFalse(self.window.grab().isNull())
        self.assertEqual(self.window.sidebar.buttons[0].text(), "")
        self.assertEqual(self.window.sidebar.buttons[0].accessibleName(), "Overview")


if __name__ == "__main__":
    unittest.main()
