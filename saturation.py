"""Saturation - one slider that boosts screen colour saturation past NVIDIA's 100% vibrance.

Uses the Windows Magnification API full-screen colour matrix. It never touches a game's files or
memory, and it works with any graphics card. Closing the app restores normal colours.

    Saturation.exe            no Python needed (from the Releases page)
    pythonw saturation.py     with Python 3.10+ (standard library only)

Settings are saved in %APPDATA%\\Saturation\\settings.json.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
from pathlib import Path

__version__ = "1.0.0"

# Rec.709 luminance weights
LR, LG, LB = 0.2126, 0.7152, 0.0722
MIN_PCT, MAX_PCT, DEFAULT_PCT = 0, 300, 100


def settings_path() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "Saturation" / "settings.json"


def saturation_matrix(s: float) -> list[float]:
    """5x5 colour matrix (row-vector convention: out[j] = sum_i in[i] * M[i][j]), flattened.
    s = 1.0 is normal colour, 0.0 is grey, 2.0 is double saturation. Every column of the 3x3 part
    sums to 1, so white stays white and greys stay grey."""
    lum = (LR, LG, LB)
    m = [0.0] * 25
    for i in range(3):
        for j in range(3):
            m[i * 5 + j] = (1 - s) * lum[i] + (s if i == j else 0.0)
    m[3 * 5 + 3] = 1.0
    m[4 * 5 + 4] = 1.0
    return m


def clamp_pct(v) -> int:
    try:
        v = int(v)
    except (TypeError, ValueError):
        return DEFAULT_PCT
    return max(MIN_PCT, min(MAX_PCT, v))


def load_value(path: Path | None = None) -> int:
    try:
        with open(path or settings_path(), "r", encoding="utf-8") as f:
            return clamp_pct(json.load(f).get("saturation", DEFAULT_PCT))
    except (OSError, ValueError, AttributeError):
        return DEFAULT_PCT


def save_value(v: int, path: Path | None = None) -> None:
    p = path or settings_path()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps({"saturation": clamp_pct(v)}), encoding="utf-8")
        os.replace(tmp, p)
    except OSError:
        pass


class ColourFilter:
    """Thin wrapper around Magnification.dll (Windows only)."""

    def __init__(self) -> None:
        from ctypes import wintypes
        self.Matrix = ctypes.c_float * 25
        self.mag = ctypes.WinDLL("Magnification.dll")
        self.mag.MagInitialize.restype = wintypes.BOOL
        self.mag.MagUninitialize.restype = wintypes.BOOL
        self.mag.MagSetFullscreenColorEffect.argtypes = [ctypes.POINTER(self.Matrix)]
        self.mag.MagSetFullscreenColorEffect.restype = wintypes.BOOL
        if not self.mag.MagInitialize():
            raise OSError("Windows would not start its colour filter (Magnification API).")
        self.active = True

    def set(self, s: float) -> bool:
        return bool(self.mag.MagSetFullscreenColorEffect(ctypes.byref(self.Matrix(*saturation_matrix(s)))))

    def close(self) -> None:
        if self.active:
            self.active = False
            try:
                self.set(1.0)
            finally:
                self.mag.MagUninitialize()


class App:
    BG = "#15171c"
    FG = "#e8e8e8"
    ACCENT = "#3ddc84"

    def __init__(self, tk, colour: ColourFilter) -> None:
        self.tk, self.colour = tk, colour
        self._save_job = None
        self.root = tk.Tk()
        self.root.title(f"Saturation {__version__}")
        self.root.configure(bg=self.BG)
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)

        self.value = tk.IntVar(value=load_value())

        top = tk.Frame(self.root, bg=self.BG)
        top.pack(fill="x", padx=16, pady=(14, 0))
        tk.Label(top, text="Saturation", bg=self.BG, fg=self.FG,
                 font=("Segoe UI", 11, "bold")).pack(side="left")
        self.readout = tk.Label(top, bg=self.BG, fg=self.ACCENT, font=("Segoe UI", 11, "bold"))
        self.readout.pack(side="right")

        tk.Scale(self.root, from_=MIN_PCT, to=MAX_PCT, orient="horizontal", length=320,
                 variable=self.value, command=lambda _v: self.apply(),
                 showvalue=False, bg=self.BG, fg=self.FG, troughcolor="#2a2e36",
                 activebackground=self.ACCENT, highlightthickness=0, bd=0,
                 sliderlength=22, width=14).pack(padx=16, pady=(6, 4))

        bottom = tk.Frame(self.root, bg=self.BG)
        bottom.pack(fill="x", padx=16, pady=(0, 14))
        tk.Label(bottom, text="100% = normal   ·   close = colours back to normal",
                 bg=self.BG, fg="#8a8f99", font=("Segoe UI", 8)).pack(side="left")
        tk.Button(bottom, text="Reset", command=self.reset, bg="#2a2e36", fg=self.FG,
                  activebackground="#3a3f4a", activeforeground=self.FG, relief="flat",
                  font=("Segoe UI", 9), padx=10).pack(side="right")

        self.apply()

    def apply(self) -> None:
        v = clamp_pct(self.value.get())
        self.readout.config(text=f"{v}%")
        self.colour.set(v / 100.0)
        # save shortly after the slider stops, not on every pixel of movement
        if self._save_job:
            self.root.after_cancel(self._save_job)
        self._save_job = self.root.after(500, lambda: save_value(v))

    def reset(self) -> None:
        self.value.set(DEFAULT_PCT)
        self.apply()

    def quit(self) -> None:
        save_value(clamp_pct(self.value.get()))
        self.colour.close()
        self.root.destroy()


def show_error(text: str) -> None:
    try:
        ctypes.windll.user32.MessageBoxW(None, text, "Saturation", 0x10)
    except Exception:
        print(text, file=sys.stderr)


def main() -> int:
    if sys.platform != "win32":
        print("Saturation needs Windows.", file=sys.stderr)
        return 1
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    import tkinter as tk
    try:
        colour = ColourFilter()
    except OSError as e:
        show_error(f"{e}\n\nSaturation needs Windows 8 or newer.")
        return 1
    try:
        App(tk, colour).root.mainloop()
    finally:
        colour.close()               # colours always go back to normal, even after an error
    return 0


if __name__ == "__main__":
    sys.exit(main())
