# Saturation

[![build](https://github.com/XJIV/Saturation/actions/workflows/build.yml/badge.svg)](https://github.com/XJIV/Saturation/actions/workflows/build.yml)

**One slider that makes your whole screen more colourful, past the 100% limit of NVIDIA's Digital Vibrance.** It works with any graphics card (NVIDIA, AMD or Intel) and any game.

- **0% to 300%.** 100% is normal colour, 0% is black and white, and 175% is a strong, punchy look.
- **Nothing to install.** Download one file and double-click it.
- **Safe.** It never touches a game's files or memory. Closing the window puts your colours back to normal.
- It remembers your last setting.

## Two versions

| | **Light** | **MED** |
|---|---|---|
| Download | [Saturation.exe](https://github.com/XJIV/Saturation/releases/latest/download/Saturation.exe) | [Saturation-MED.exe](https://github.com/XJIV/Saturation/releases/latest/download/Saturation-MED.exe) |
| Size | about 12 MB | about 50 MB |
| Look | A simple window | A retro green-screen terminal look, with PHOSPHOR and VOID themes |
| Features | Slider from 0% to 300%. Remembers your last setting. | Everything in Light, plus: 4 presets (NORMAL, VIVID, PUNCHY, MAX) that you can change, a before/after colour preview, a hotkey (Ctrl+Shift+F7) to turn the filter on or off, a tray icon, Start with Windows (off by default), and settings Export and Import |
| Best for | Very weak PCs and the smallest download | People who want more options and the look |

![Saturation MED, PHOSPHOR theme](docs/screenshots/saturation-med-phosphor.png)

There is also a darker **VOID** theme. Press the `THEME` button at the top right to switch.

## How to use (Light)

1. **[Download Saturation.exe](https://github.com/XJIV/Saturation/releases/latest/download/Saturation.exe)** (always the latest version).
2. Double-click it.
   - If Windows shows **"Windows protected your PC"**, click **More info**, then **Run anyway**. This appears for any new program that isn't from a big company and isn't code-signed.
3. Move the slider. The window stays on top so you can tune while you play.
4. Close the window to get normal colours back.

**Have Python?** You can run the code directly instead: download the repo and double-click `Saturation.pyw` (Python 3.10 or newer, standard library only).

## How to use MED

1. **[Download Saturation-MED.exe](https://github.com/XJIV/Saturation/releases/latest/download/Saturation-MED.exe)** and double-click it. The same "Windows protected your PC" note as above can appear.
2. Pick a preset (NORMAL, VIVID, PUNCHY or MAX), or move the strength slider or the `<` and `>` buttons (5% steps). 100% is normal.
3. Press `Ctrl+Shift+F7` to turn the filter on or off. If another program already uses this key, the window says BUSY. Nothing is stolen from the other program.
4. To change a preset, set the strength you like, select that preset tab, and press `STORE IN PRESET`.
5. `DEFAULTS` (or `F5`) puts the settings back to normal. `EXPORT` and `IMPORT` save and load your settings as a `.json` file.
6. If a tray icon is available, closing the window hides it in the tray. The tray menu has ON / OFF, VIVID, PUNCHY, MAX, OPEN and QUIT. Choose QUIT to close the app and get normal colours back. Without a tray, closing the window quits.

## How it works

Windows has a built-in full-screen colour filter, part of its Magnification API. Saturation gives it a colour matrix that pushes every colour away from grey by the amount you pick, while white, black and greys stay the same. It's under 200 lines of readable Python in [`saturation.py`](saturation.py).

## Good to know

- **Games in exclusive full-screen mode** may bypass the filter. If you don't see a change in a game, switch the game to **borderless** or **windowed** full screen.
- **Online games and tournaments:** the filter is a Windows setting. It doesn't read or change the game. But some tournaments **don't allow colour filters** in their rules. Check the rules of your game before using it in ranked play. You use it at your own risk.
- **If colours ever stay changed** (for example after a crash), start Saturation again and close it, or sign out of Windows.
- Settings are saved in `%APPDATA%\Saturation\settings.json`. Delete that folder to forget them.
- Needs Windows 8 or newer.
- **MED settings** are saved in `%APPDATA%\Saturation-MED\settings.json`. To open the folder, press `Win+R`, type `%APPDATA%\Saturation-MED` and press Enter. Delete the folder to forget them.
- **Start with Windows** is off by default. It is only switched on if you tick the box, and untick removes it.
- **MED needs no admin rights, uses no network and sends no telemetry.**

## Antivirus and SHA256

Both `Saturation.exe` and `Saturation-MED.exe` are the Python code packed with PyInstaller. Some antivirus programs are suspicious of packed programs in general. Both files are built by GitHub Actions directly from the code in this repo (see the build log of each release). Each release has a `SHA256.txt` that lists the hash of both files, so you can check your download:

  ```powershell
  Get-FileHash .\Saturation.exe -Algorithm SHA256
  Get-FileHash .\Saturation-MED.exe -Algorithm SHA256
  ```

## XV Toolkit

Want all 5 tools in one app? See **[XV Toolkit](https://github.com/XJIV/XV-Toolkit)**.

## For developers

```
saturation.py         the whole Light app: colour matrix, settings, window
Saturation.pyw        double-click launcher for Python users (no console window)
tests/                offline tests (they don't change your screen)
med/
  saturation_page.py  the MED page (strength, presets, preview)
  saturation_med.py   MED main: window, tray, hotkey, single instance
  xvkit/              shared UI kit (a synced copy, do not edit here)
  tests/              MED tests
  tools/              screenshot script
  requirements-med.txt
```

```powershell
python -m unittest discover -s tests
pip install -r med/requirements-med.txt
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s med/tests
```

Pushing a tag like `v1.1.0` makes GitHub build `Saturation.exe`, `Saturation-MED.exe` and `SHA256.txt` and publish them as a release.

## License

MIT. See [LICENSE](LICENSE). The MED edition bundles the fonts VT323 and IBM Plex Mono under the SIL Open Font License (license files in `med/xvkit/fonts/`).

The MED and XV Toolkit exes bundle Qt for Python (PySide6 6.12.1), used unchanged under the GNU LGPL v3. Source: https://code.qt.io/cgit/pyside/pyside-setup.git/ . You can also run the MED code from source with your own copy of PySide6 (`pip install -r med/requirements-med.txt`).
