"""Render the Saturation MED page offscreen in both themes (fake colour filter, temp settings)."""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent.parent
for p in (str(ROOT), str(ROOT / "med")):
    sys.path.insert(0, p)

from PySide6.QtWidgets import QApplication  # noqa: E402

from saturation_page import SaturationPage, clean_settings  # noqa: E402
from xvkit.store import SettingsStore  # noqa: E402
from xvkit.theme import load_fonts  # noqa: E402
from xvkit.widgets import TermWindow  # noqa: E402


class Fake:
    def set(self, s):
        return True

    def close(self):
        pass


def main() -> None:
    app = QApplication.instance() or QApplication([])
    load_fonts()
    out = ROOT / "docs" / "screenshots"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        store = SettingsStore(Path(d) / "settings.json", clean_settings)
        win = TermWindow("SATURATION MED", "FILTER")
        page = SaturationPage(store, Fake())
        win.body.addWidget(page)
        page.apply_preset("PUNCHY")
        win.resize(700, 560)
        win.show()
        for name in ("PHOSPHOR", "VOID"):
            win.set_theme(name)
            app.processEvents()
            win.grab().save(str(out / f"saturation-med-{name.lower()}.png"))
        store.flush()


if __name__ == "__main__":
    main()
