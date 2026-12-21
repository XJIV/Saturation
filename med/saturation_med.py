"""Saturation MED: terminal-look edition. Run with pythonw med/saturation_med.py or Saturation-MED.exe."""
from __future__ import annotations

import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for _p in (getattr(sys, "_MEIPASS", None), str(_HERE.parent), str(_HERE)):
    if _p and _p not in sys.path:
        sys.path.insert(0, _p)

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from saturation import ColourFilter  # noqa: E402
from saturation_page import SaturationPage, clean_settings  # noqa: E402
from xvkit.platform import MOD_CONTROL, MOD_SHIFT, Hotkeys, single_instance, start_with_windows  # noqa: E402
from xvkit.store import SettingsStore  # noqa: E402
from xvkit.theme import THEMES, build_qss, load_fonts  # noqa: E402
from xvkit.tray import Tray  # noqa: E402
from xvkit.widgets import TermWindow  # noqa: E402

APP = "Saturation"
HOTKEY_ID, VK_F7 = 1, 0x76


def settings_path() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / f"{APP}-MED" / "settings.json"


def _icon(colour: str) -> QIcon:
    pm = QPixmap(32, 32)
    pm.fill(QColor("#000000"))
    p = QPainter(pm)
    p.setPen(QColor(colour))
    p.drawRect(2, 2, 27, 27)
    p.fillRect(8, 8, 16, 16, QColor(colour))
    p.end()
    return QIcon(pm)


def _command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = Path(sys.executable).with_name("pythonw.exe")
    return f'"{exe if exe.exists() else sys.executable}" "{Path(__file__).resolve()}"'


def main(run=None) -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    load_fonts()
    if not single_instance(f"Local\\XV-{APP}-MED"):
        QMessageBox.warning(None, "SATURATION", "SATURATION MED IS ALREADY RUNNING.\n\n"
                            "OPEN IT FROM THE TRAY ICON (NEAR THE CLOCK).")
        return 0
    try:
        colour = ColourFilter()
    except Exception:  # noqa: BLE001  (no Magnification API: the page says so in red)
        colour = None
    hot = None
    try:
        store = SettingsStore(settings_path(), clean_settings)
        cfg = clean_settings(store.load())
        app.setStyleSheet(build_qss(THEMES[cfg["theme"]]))
        page = SaturationPage(store, colour)
        win = TermWindow("SATURATION MED", "FILTER", cfg["theme"])
        win.body.addWidget(page)
        win.theme_changed.connect(page.set_theme_name)
        win.setMinimumWidth(640)

        hot = Hotkeys()

        def sync_hotkey(on: bool) -> None:
            if on:
                page.hotkey_status(hot.register(HOTKEY_ID, MOD_CONTROL | MOD_SHIFT, VK_F7))
            else:
                hot.unregister(HOTKEY_ID)
        hot.pressed.connect(lambda i: page.toggle() if i == HOTKEY_ID else None)
        page.hotkey_toggled.connect(sync_hotkey)

        def set_autostart(on: bool) -> None:
            try:
                start_with_windows(f"XV {APP}", _command() if on else None)
            except OSError:
                page.autostart_failed(on)
        page.start_toggled.connect(set_autostart)
        sync_hotkey(cfg["hotkey_on"])

        def quit_app() -> None:
            page.shutdown()
            app.quit()

        def show_win() -> None:
            win.showNormal()
            win.raise_()
            win.activateWindow()

        actions = [("ON / OFF", page.toggle)]
        actions += [(n, (lambda n=n: page.apply_preset(n))) for n in ("VIVID", "PUNCHY", "MAX")]
        actions += [("OPEN", show_win), ("QUIT", quit_app)]
        tray = Tray(_icon(THEMES[cfg["theme"]].text), "Saturation MED", actions, on_activate=show_win)
        has_tray = tray.show()
        app.setQuitOnLastWindowClosed(not has_tray)

        def close_event(ev) -> None:
            if has_tray:
                ev.ignore()
                win.hide()
            else:
                page.shutdown()
                ev.accept()
        win.closeEvent = close_event
        win.show()
        code = (run or app.exec)()
        tray.hide()
        return int(code or 0)
    finally:
        if hot is not None:
            hot.close()
        if colour is not None:
            # close() restores normal colours and calls MagUninitialize; this runs also on Ctrl+C or an
            # error. If the process is killed instead, Windows drops the Magnification effect by itself.
            colour.close()


if __name__ == "__main__":
    sys.exit(main())
