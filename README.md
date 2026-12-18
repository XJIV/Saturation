# Saturation

[![build](https://github.com/XJIV/Saturation/actions/workflows/build.yml/badge.svg)](https://github.com/XJIV/Saturation/actions/workflows/build.yml)

**One slider that makes your whole screen more colourful, past the 100% limit of NVIDIA's Digital Vibrance.** It works with any graphics card (NVIDIA, AMD or Intel) and any game.

- **0% to 300%.** 100% is normal colour, 0% is black and white, and 175% is a strong, punchy look.
- **Nothing to install.** Download one file and double-click it.
- **Safe.** It never touches a game's files or memory. Closing the window puts your colours back to normal.
- It remembers your last setting.

## How to use

1. **[Download Saturation.exe](https://github.com/XJIV/Saturation/releases/latest/download/Saturation.exe)** (always the latest version).
2. Double-click it.
   - If Windows shows **"Windows protected your PC"**, click **More info**, then **Run anyway**. This appears for any new program that isn't from a big company and isn't code-signed.
3. Move the slider. The window stays on top so you can tune while you play.
4. Close the window to get normal colours back.

**Have Python?** You can run the code directly instead: download the repo and double-click `Saturation.pyw` (Python 3.10 or newer, standard library only).

## How it works

Windows has a built-in full-screen colour filter, part of its Magnification API. Saturation gives it a colour matrix that pushes every colour away from grey by the amount you pick, while white, black and greys stay the same. It's under 200 lines of readable Python in [`saturation.py`](saturation.py).

## Good to know

- **Games in exclusive full-screen mode** may bypass the filter. If you don't see a change in a game, switch the game to **borderless** or **windowed** full screen.
- **Antivirus:** `Saturation.exe` is the Python script packed with PyInstaller. Some antivirus programs are suspicious of packed programs in general. The `.exe` is built by GitHub Actions directly from the code in this repo (see the build log of each release), and each release lists its SHA256 hash so you can check your download:

  ```powershell
  Get-FileHash .\Saturation.exe -Algorithm SHA256
  ```

- **If colours ever stay changed** (for example after a crash), start Saturation again and close it, or sign out of Windows.
- Settings are saved in `%APPDATA%\Saturation\settings.json`. Delete that folder to forget them.
- Needs Windows 8 or newer.

## For developers

```
saturation.py         the whole app: colour matrix, settings, window
Saturation.pyw        double-click launcher for Python users (no console window)
tests/                offline tests (they don't change your screen)
```

```powershell
python -m unittest discover -s tests
```

Pushing a tag like `v1.0.1` makes GitHub build `Saturation.exe` and publish it as a release.

## License

MIT. See [LICENSE](LICENSE).
