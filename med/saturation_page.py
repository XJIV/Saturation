"""Saturation MED page: strength row, presets, before/after preview. Importable by XV Toolkit.

No QApplication, tray, mutex or global hotkey here; the main (or the Toolkit) owns those.
All colour maths comes from the Light module `saturation`.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QShortcut, QKeySequence
from PySide6.QtWidgets import (QCheckBox, QFileDialog, QHBoxLayout, QLabel, QPushButton, QSlider,
                               QVBoxLayout, QWidget, QSizePolicy)

import saturation
from xvkit import widgets as W
from xvkit.text import block_bar
from xvkit.widgets import DotRow, FirstRunHint, MenuTabs, StatusLine

DEFAULT_PRESETS = {"NORMAL": 100, "VIVID": 150, "PUNCHY": 175, "MAX": 250}
SAMPLES = ("#b3655c", "#6f9a62", "#5e7fae")
STEP = 5


def clean_settings(raw) -> dict:
    """Any input becomes valid settings."""
    raw = raw if isinstance(raw, dict) else {}
    presets_in = raw.get("presets") if isinstance(raw.get("presets"), dict) else {}
    presets = {k: saturation.clamp_pct(presets_in.get(k, d)) for k, d in DEFAULT_PRESETS.items()}
    theme = raw.get("theme")
    return {
        "level": saturation.clamp_pct(raw.get("level", saturation.DEFAULT_PCT)),
        "presets": presets,
        "hotkey_on": raw.get("hotkey_on") if isinstance(raw.get("hotkey_on"), bool) else True,
        "start_with_windows": raw.get("start_with_windows") is True,
        "theme": theme if theme in ("PHOSPHOR", "VOID") else "PHOSPHOR",
    }


def transform_colour(rgb, s: float) -> tuple[int, int, int]:
    """Apply Light's colour matrix (row-vector convention) to one 0..255 colour."""
    m = saturation.saturation_matrix(s)
    out = []
    for j in range(3):
        v = sum(rgb[i] * m[i * 5 + j] for i in range(3))
        out.append(max(0, min(255, int(round(v)))))
    return tuple(out)  # type: ignore[return-value]


def _hex_rgb(c: str) -> tuple[int, int, int]:
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


class PreviewWidget(QWidget):
    """Left: three sample colours as they are. Right: the same colours after the filter."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._level = 100
        self.setMinimumHeight(90)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setToolTip("Left: three sample colours as they are. Right: the same colours with the current strength.")

    def set_level(self, pct: int) -> None:
        self._level = saturation.clamp_pct(pct)
        self.update()

    def paintEvent(self, _e) -> None:
        t = W._active
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(t.panel))
        w, h = self.width(), self.height()
        half = (w - 24) / 2
        top, sh = 22, h - 22 - 6
        p.setPen(QColor(t.dim))
        p.drawText(QRectF(6, 0, half, 18), Qt.AlignLeft | Qt.AlignVCenter, "NORMAL")
        p.drawText(QRectF(12 + half + 6, 0, half, 18), Qt.AlignLeft | Qt.AlignVCenter,
                   f"WITH FILTER {self._level}%")
        cell = half / len(SAMPLES)
        for side in (0, 1):
            x0 = 6 + side * (half + 12)
            for n, hexcol in enumerate(SAMPLES):
                rgb = _hex_rgb(hexcol)
                if side:
                    rgb = transform_colour(rgb, self._level / 100.0)
                p.fillRect(QRectF(x0 + n * cell, top, cell - 4, sh), QColor(*rgb))
        p.setPen(QPen(QColor(t.border), 1))
        p.drawRect(0, 0, w - 1, h - 1)
        p.end()


class SaturationPage(QWidget):
    hotkey_toggled = Signal(bool)
    start_toggled = Signal(bool)

    def __init__(self, store, colour, parent=None):
        super().__init__(parent)
        self.store, self.colour = store, colour
        self._s = clean_settings(store.load())
        self._level = self._s["level"]
        self._enabled = True
        self._closed = False
        self._build()
        self._apply()

    # ---- state ----
    @property
    def level(self) -> int:
        return self._level

    @property
    def enabled(self) -> bool:
        return self._enabled

    def settings(self) -> dict:
        d = dict(self._s)
        d["level"] = self._level
        return clean_settings(d)

    def _save(self) -> None:
        self._s = self.settings()
        self.store.save_soon(self._s)

    def set_level(self, pct) -> None:
        self._level = saturation.clamp_pct(pct)
        self._enabled = True
        self._apply()
        self._save()

    def toggle(self) -> None:
        self._enabled = not self._enabled
        self._apply()

    def set_enabled(self, on: bool) -> None:
        if bool(on) != self._enabled:
            self.toggle()

    def apply_preset(self, name: str) -> None:
        if name in self._s["presets"]:
            self.set_level(self._s["presets"][name])
            self.tabs.blockSignals(True)
            self.tabs.select(list(DEFAULT_PRESETS).index(name))
            self.tabs.blockSignals(False)

    def store_preset(self, name: str) -> None:
        if name in DEFAULT_PRESETS:
            self._s["presets"][name] = self._level
            self._save()

    def set_theme_name(self, name: str) -> None:
        self._s["theme"] = name
        self._save()

    def reset_defaults(self) -> None:
        """Back to defaults. Theme and start-with-Windows stay as they are (autostart is never touched)."""
        keep = {"theme": self._s["theme"], "start_with_windows": self._s["start_with_windows"]}
        self._s = clean_settings(keep)
        self.hotkey_check.setChecked(True)
        self.tabs.blockSignals(True)
        self.tabs.select(0)  # NORMAL, so the tab matches 100%
        self.tabs.blockSignals(False)
        self.set_level(self._s["level"])

    def shutdown(self) -> None:
        """Colours back to normal and release the filter. Safe to call twice."""
        if self._closed:
            return
        self._closed = True
        self._save()
        self.store.flush()
        if self.colour is not None:
            try:
                self.colour.set(1.0)
            finally:
                self.colour.close()

    # ---- applying ----
    def _apply(self) -> None:
        shown = self._level if self._enabled else saturation.DEFAULT_PCT
        ok = None
        if self.colour is not None and not self._closed:
            try:
                ok = bool(self.colour.set(shown / 100.0))
            except Exception:  # noqa: BLE001
                ok = False
        self.slider.blockSignals(True)
        self.slider.setValue(self._level)
        self.slider.blockSignals(False)
        self.strength.set_value(f"{block_bar(self._level, 300, 16)} {self._level}%")
        self.state.set_value("ON" if self._enabled else "OFF (NORMAL COLOURS)", not self._enabled)
        self.preview.set_level(shown)
        if self.colour is None:
            self.status.show("COLOUR FILTER UNAVAILABLE", True)
        elif ok is False:
            self.status.show("WINDOWS REFUSED THE COLOUR CHANGE", True)
        else:
            self.status.show("FILTER " + ("ACTIVE" if self._enabled else "OFF"), False)

    def hotkey_status(self, registered: bool) -> None:
        if registered:
            self.hotkey_note.setText("CTRL+SHIFT+F7 TURNS THE FILTER ON OR OFF")
            self.hotkey_note.setProperty("alert", False)
        else:
            self.hotkey_note.setText("CTRL+SHIFT+F7: BUSY (ANOTHER PROGRAM HAS IT)")
            self.hotkey_note.setProperty("alert", True)
        W._repolish(self.hotkey_note)

    # ---- files ----
    def export_settings(self, path) -> None:
        self.store.save(self.settings())
        self.store.export_to(Path(path))

    def import_settings(self, path) -> None:
        """IMPORT never changes the theme or start-with-Windows: both stay as they are."""
        keep = {"theme": self._s["theme"], "start_with_windows": self._s["start_with_windows"]}
        imported = clean_settings(self.store.import_from(Path(path)))
        imported.update(keep)
        self._s = clean_settings(imported)
        self.store.save(self._s)  # at once: the file on disk never holds the imported theme or autostart
        self._level = self._s["level"]
        self.hotkey_check.setChecked(self._s["hotkey_on"])
        self._enabled = True
        self._apply()

    def _export_dialog(self) -> None:
        f, _ = QFileDialog.getSaveFileName(self, "Export settings", "saturation-settings.json", "JSON (*.json)")
        if f:
            self.export_settings(f)
            self.status.show("EXPORTED", False)

    def _import_dialog(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "Import settings", "", "JSON (*.json)")
        if f:
            self.import_settings(f)
            self.status.show("IMPORTED", False)

    # ---- UI ----
    def _build(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        lay.addWidget(FirstRunHint(
            "PICK A PRESET OR MOVE THE STRENGTH. 100% IS NORMAL. QUIT PUTS COLOURS BACK.",
            "saturation_med", self.store))
        self.tabs = MenuTabs(list(DEFAULT_PRESETS))
        for i, name in enumerate(DEFAULT_PRESETS):
            self.tabs.tab(i).setToolTip(f"Apply the {name.title()} preset.")
        self.tabs.changed.connect(lambda i: self.apply_preset(list(DEFAULT_PRESETS)[i]))
        lay.addWidget(self.tabs)

        self.strength = DotRow("STRENGTH", lambda: self.set_level(self._level - STEP),
                               lambda: self.set_level(self._level + STEP))
        lay.addWidget(self.strength)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(saturation.MIN_PCT, saturation.MAX_PCT)
        self.slider.setToolTip("Colour strength from 0 to 300 percent. 100 is normal.")
        self.slider.setAccessibleName("Strength")
        self.slider.valueChanged.connect(self.set_level)
        lay.addWidget(self.slider)
        self.state = DotRow("FILTER")
        lay.addWidget(self.state)

        self.preview = PreviewWidget()
        lay.addWidget(self.preview)

        row = QHBoxLayout()
        self.store_btn = QPushButton("STORE IN PRESET")
        self.store_btn.setToolTip("Save the current strength into the selected preset tab.")
        self.store_btn.clicked.connect(
            lambda: self.store_preset(list(DEFAULT_PRESETS)[max(0, self.tabs.current())]))
        row.addWidget(self.store_btn)
        row.addStretch(1)
        for text, tip, fn in (
                ("DEFAULTS", "Put every setting back to its default (F5).", self.reset_defaults),
                ("EXPORT", "Save these settings to a .json file.", self._export_dialog),
                ("IMPORT", "Load settings from a .json file.", self._import_dialog)):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(fn)
            row.addWidget(b)
        lay.addLayout(row)
        QShortcut(QKeySequence("F5"), self, activated=self.reset_defaults)

        self.hotkey_check = QCheckBox("HOTKEY CTRL+SHIFT+F7")
        self.hotkey_check.setChecked(self._s["hotkey_on"])
        self.hotkey_check.setToolTip("Turn the Ctrl+Shift+F7 on/off hotkey on or off.")
        self.hotkey_check.toggled.connect(self._hotkey_checked)
        lay.addWidget(self.hotkey_check)
        self.hotkey_note = QLabel("CTRL+SHIFT+F7 TURNS THE FILTER ON OR OFF")
        self.hotkey_note.setProperty("dim", True)
        self.hotkey_note.setToolTip("Shows whether the hotkey could be registered.")
        lay.addWidget(self.hotkey_note)
        self.start_check = QCheckBox("START WITH WINDOWS")
        self.start_check.setChecked(self._s["start_with_windows"])
        self.start_check.setToolTip("Start this app when you sign in to Windows. Off by default.")
        self.start_check.toggled.connect(self._start_checked)
        lay.addWidget(self.start_check)
        self.status = StatusLine()
        self.status.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        lay.addWidget(self.status)
        lay.addStretch(1)

    def _hotkey_checked(self, on: bool) -> None:
        self._s["hotkey_on"] = bool(on)
        self._save()
        self.hotkey_toggled.emit(bool(on))

    def autostart_failed(self, wanted: bool) -> None:
        """Windows refused the Run key change: put the box back, say so in red, never keep True."""
        self.start_check.blockSignals(True)
        self.start_check.setChecked(not wanted)
        self.start_check.blockSignals(False)
        self._s["start_with_windows"] = not wanted
        self._save()
        self.status.show("START WITH WINDOWS FAILED", True)

    def _start_checked(self, on: bool) -> None:
        self._s["start_with_windows"] = bool(on)
        self._save()
        self.start_toggled.emit(bool(on))
