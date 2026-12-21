"""MED Saturation tests. Run from the repo root with QT_QPA_PLATFORM=offscreen.
They use a fake colour filter and a temp settings folder; nothing on this PC changes."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent.parent
for p in (str(ROOT), str(ROOT / "med")):
    if p not in sys.path:
        sys.path.insert(0, p)

from PySide6.QtWidgets import QApplication  # noqa: E402

import saturation  # noqa: E402
from xvkit.store import SettingsStore  # noqa: E402
from xvkit.widgets import assert_all_tooltips  # noqa: E402
import saturation_page as sp  # noqa: E402

app = QApplication.instance() or QApplication([])


class FakeColour:
    def __init__(self, ok=True):
        self.calls, self.closed, self.ok = [], 0, ok

    def set(self, s):
        self.calls.append(s)
        return self.ok

    def close(self):
        self.closed += 1


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "settings.json"
        self.store = SettingsStore(self.path, sp.clean_settings)
        self.colour = FakeColour()

    def page(self, colour="fake"):
        pg = sp.SaturationPage(self.store, self.colour if colour == "fake" else colour)
        self.addCleanup(pg.deleteLater)
        return pg


class PageTests(Base):
    def test_set_level_clamps_and_calls_filter(self):
        pg = self.page()
        pg.set_level(180)
        self.assertEqual((pg.level, self.colour.calls[-1]), (180, 1.8))
        pg.set_level(999)
        self.assertEqual((pg.level, self.colour.calls[-1]), (300, 3.0))
        pg.set_level(-5)
        self.assertEqual((pg.level, self.colour.calls[-1]), (0, 0.0))
        pg.set_level("junk")
        self.assertEqual(pg.level, 100)

    def test_toggle_hotkey_returns_to_100_and_back(self):
        pg = self.page()
        pg.set_level(170)
        pg.toggle()
        self.assertEqual(self.colour.calls[-1], 1.0)
        self.assertEqual(pg.level, 170)          # level is remembered
        self.assertFalse(pg.enabled)
        pg.toggle()
        self.assertEqual(self.colour.calls[-1], 1.7)
        self.assertTrue(pg.enabled)

    def test_quit_restores_normal(self):
        pg = self.page()
        pg.set_level(220)
        pg.shutdown()
        self.assertEqual(self.colour.calls[-1], 1.0)
        self.assertGreaterEqual(self.colour.closed, 1)

    def test_no_colour_filter_page_still_works(self):
        pg = self.page(colour=None)
        pg.set_level(150)
        self.assertEqual(pg.level, 150)
        self.assertEqual(pg.status.text(), "COLOUR FILTER UNAVAILABLE")
        self.assertTrue(pg.status.property("alert"))
        pg.shutdown()

    def test_failed_filter_call_shows_alert(self):
        self.colour.ok = False
        pg = self.page()
        pg.set_level(150)
        self.assertTrue(pg.status.property("alert"))

    def test_presets_and_defaults(self):
        pg = self.page()
        pg.apply_preset("PUNCHY")
        self.assertEqual(pg.level, 175)
        pg.set_level(40)
        pg.reset_defaults()
        self.assertEqual(pg.level, 100)

    def test_defaults_keep_theme_and_autostart(self):
        self.store.save({"level": 200, "start_with_windows": True, "theme": "VOID"})
        pg = self.page()
        got = []
        pg.start_toggled.connect(got.append)
        pg.reset_defaults()
        self.assertEqual(pg.level, 100)
        self.assertTrue(pg.settings()["start_with_windows"])
        self.assertEqual(pg.settings()["theme"], "VOID")
        self.assertTrue(pg.start_check.isChecked())
        self.assertEqual(got, [])
        self.assertEqual(pg.tabs.current(), 0)   # NORMAL tab matches 100%

    def test_store_preset(self):
        pg = self.page()
        pg.set_level(130)
        pg.store_preset("VIVID")
        self.assertEqual(pg.settings()["presets"]["VIVID"], 130)

    def test_settings_garbage_gives_defaults(self):
        for raw in (None, 5, "x", [], {"level": "abc", "presets": 7, "hotkey_on": "no"},
                    {"level": 9999, "presets": {"VIVID": -4, "BOGUS": 3}, "extra": 1}):
            c = sp.clean_settings(raw)
            self.assertTrue(0 <= c["level"] <= 300)
            self.assertEqual(set(c["presets"]), {"NORMAL", "VIVID", "PUNCHY", "MAX"})
            self.assertIsInstance(c["hotkey_on"], bool)
            self.assertNotIn("extra", c)
        self.assertEqual(sp.clean_settings({})["presets"],
                         {"NORMAL": 100, "VIVID": 150, "PUNCHY": 175, "MAX": 250})
        self.assertEqual(sp.clean_settings({"level": 9999})["level"], 300)

    def test_level_saved_and_restored(self):
        pg = self.page()
        pg.set_level(210)
        self.store.flush()
        pg2 = self.page()
        self.assertEqual(pg2.level, 210)

    def test_export_import(self):
        pg = self.page()
        pg.set_level(160)
        out = Path(self.tmp.name) / "exp.json"
        pg.export_settings(out)
        pg.set_level(50)
        pg.import_settings(out)
        self.assertEqual(pg.level, 160)

    def test_import_never_changes_theme_or_autostart(self):
        self.store.save({"level": 120, "theme": "PHOSPHOR", "start_with_windows": False})
        pg = self.page()
        got, themes = [], []
        pg.start_toggled.connect(got.append)
        incoming = Path(self.tmp.name) / "in.json"
        incoming.write_text(json.dumps({"level": 200, "theme": "VOID", "start_with_windows": True}),
                            encoding="utf-8")
        pg.import_settings(incoming)
        self.assertEqual(pg.level, 200)
        self.assertEqual(got, [])
        self.assertFalse(pg.start_check.isChecked())
        for d in (pg.settings(), json.loads(self.path.read_text(encoding="utf-8"))):
            self.assertEqual(d["theme"], "PHOSPHOR")
            self.assertFalse(d["start_with_windows"])
            self.assertEqual(d["level"], 200)

    def test_autostart_failed_reverts_box_and_never_saves_true(self):
        pg = self.page()
        pg.start_check.setChecked(True)
        pg.autostart_failed(True)
        self.assertFalse(pg.start_check.isChecked())
        self.assertFalse(pg.settings()["start_with_windows"])
        self.store.flush()
        self.assertFalse(json.loads(self.path.read_text(encoding="utf-8"))["start_with_windows"])

    def test_hint_matches_quit_behaviour(self):
        self.assertIn("QUIT PUTS COLOURS BACK", (ROOT / "med" / "saturation_page.py").read_text(encoding="utf-8"))

    def test_all_controls_have_tooltips(self):
        self.assertEqual(assert_all_tooltips(self.page()), [])

    def test_gui_not_stuck_after_hide(self):
        pg = self.page()
        pg.set_level(120)
        pg.hide()
        self.assertEqual(pg.level, 120)


class PreviewTests(unittest.TestCase):
    def test_transform_normal_and_grey(self):
        for c in sp.SAMPLES:
            rgb = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
            self.assertEqual(sp.transform_colour(rgb, 1.0), rgb)
        g = sp.transform_colour((179, 101, 92), 0.0)
        self.assertTrue(max(g) - min(g) <= 1)

    def test_transform_matches_light_matrix_and_clamps(self):
        m = saturation.saturation_matrix(2.5)
        r, g, b = 179, 101, 92
        exp = tuple(max(0, min(255, round(sum(v * m[i * 5 + j] for i, v in enumerate((r, g, b))))))
                    for j in range(3))
        self.assertEqual(sp.transform_colour((r, g, b), 2.5), exp)
        self.assertTrue(all(0 <= v <= 255 for v in sp.transform_colour((250, 5, 5), 3.0)))

    def test_preview_paints(self):
        w = sp.PreviewWidget()
        w.set_level(200)
        w.resize(400, 120)
        img = w.grab().toImage()
        self.assertFalse(img.isNull())


class MainTests(unittest.TestCase):
    def _run_main(self, run, settings=None):
        import saturation_med as sm
        from PySide6.QtCore import QObject, Signal
        colour = FakeColour()
        hots = []

        class FakeHot(QObject):
            pressed = Signal(int)

            def __init__(self, *a, **k):
                super().__init__()
                hots.append(self)

            def register(self, *a):
                return True

            def unregister(self, *a):
                pass

            def close(self):
                pass

        for name, val in (("ColourFilter", lambda: colour), ("Hotkeys", FakeHot),
                          ("single_instance", lambda name: True)):
            old = getattr(sm, name)
            self.addCleanup(setattr, sm, name, old)
            setattr(sm, name, val)
        with tempfile.TemporaryDirectory() as d:
            old = os.environ.get("APPDATA")
            os.environ["APPDATA"] = d
            self.addCleanup(lambda: os.environ.__setitem__("APPDATA", old) if old
                            else os.environ.pop("APPDATA", None))
            if settings is not None:
                sf = Path(d) / "Saturation-MED" / "settings.json"
                sf.parent.mkdir(parents=True)
                sf.write_text(json.dumps(settings), encoding="utf-8")
            try:
                result = sm.main(run=(lambda: run(hots[0], colour)) if settings is not None else run)
            except BaseException as e:  # noqa: BLE001
                result = e
        return colour, result

    def test_second_start_shows_message(self):
        import saturation_med as sm
        shown = []
        for name, val in (("single_instance", lambda name: False),
                          ("QMessageBox", type("MB", (), {"warning": staticmethod(lambda *a: shown.append(a))}))):
            old = getattr(sm, name)
            self.addCleanup(setattr, sm, name, old)
            setattr(sm, name, val)
        self.assertEqual(sm.main(), 0)
        self.assertEqual(len(shown), 1)
        self.assertIn("ALREADY RUNNING", shown[0][2])

    def test_autostart_oserror_reverts_box(self):
        import saturation_med as sm
        old = sm.start_with_windows

        def boom(*a, **k):
            raise OSError("denied")
        sm.start_with_windows = boom
        self.addCleanup(setattr, sm, "start_with_windows", old)
        seen = {}

        def run(hot, colour):
            page = [w for w in app.allWidgets() if isinstance(w, sp.SaturationPage)][-1]
            page.start_check.setChecked(True)
            seen["checked"] = page.start_check.isChecked()
            seen["saved"] = page.settings()["start_with_windows"]
            seen["status"] = page.status.text() if hasattr(page.status, "text") else ""
            return 0
        colour, r = self._run_main(run, settings={"level": 150})
        self.assertEqual(r, 0)
        self.assertEqual((seen["checked"], seen["saved"]), (False, False))

    def test_hotkey_press_toggles(self):
        def run(hot, colour):
            hot.pressed.emit(1)
            off = colour.calls[-1]
            hot.pressed.emit(1)
            self.assertEqual((off, colour.calls[-1]), (1.0, 1.7))
            return 0
        colour, r = self._run_main(run, settings={"level": 170})
        self.assertEqual(r, 0)

    def test_restore_on_next_start(self):
        # main() must close the colour filter in `finally`: normal end, error, Ctrl+C.
        colour, r = self._run_main(lambda: 0)
        self.assertEqual(r, 0)
        self.assertGreaterEqual(colour.closed, 1)

        def boom():
            raise RuntimeError("x")
        colour, r = self._run_main(boom)
        self.assertIsInstance(r, RuntimeError)
        self.assertGreaterEqual(colour.closed, 1)

        def ctrl_c():
            raise KeyboardInterrupt
        colour, r = self._run_main(ctrl_c)
        self.assertIsInstance(r, KeyboardInterrupt)
        self.assertGreaterEqual(colour.closed, 1)

    def test_no_handle_in_med_sources(self):
        for f in (ROOT / "med").rglob("*.py"):
            self.assertNotIn("XJ" + "IV", f.read_text(encoding="utf-8"), f.name)


if __name__ == "__main__":
    unittest.main()
