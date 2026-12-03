# BC Sans for desktop programs

The bundled fonts (`assets/fonts/BCSans-*.woff`, `.woff2`) are web fonts. Desktop programs, including Java clients such as the Oracle Forms Standalone Launcher and office apps, need TrueType or OpenType fonts installed in the operating system.

## Install

```bash
python3 scripts/install_bc_sans_desktop.py --install     # convert and install for the current user
python3 scripts/install_bc_sans_desktop.py --check       # list installed BC Sans files
python3 scripts/install_bc_sans_desktop.py --uninstall   # remove them
python3 scripts/install_bc_sans_desktop.py --out DIR     # convert only (to deploy by other means)
```

- Converts the six WOFF 1.0 files (Regular, Italic, Bold, Bold Italic, Light, Light Italic) to `.ttf`. WOFF 1.0 is zlib-compressed font tables, so only the Python standard library is needed; WOFF 2 is not read.
- Installs for the current user only, without administrator rights: macOS `~/Library/Fonts`, Linux `~/.local/share/fonts` (then `fc-cache`), Windows `%LOCALAPPDATA%\Microsoft\Windows\Fonts`. On Windows, a per-user font may also need registering by opening it once; use the operating system's installer for all users.
- The font family name inside the files is `BC Sans`, the name to use in programs (`FontName="BC Sans"` in Oracle Forms).
- Restart programs afterwards: Java reads the font list when it starts.

Verified on macOS (2026-12-02): conversion of all six files (`file` reports TrueType, family BC Sans) and installation to `~/Library/Fonts`.

## Licence

BC Sans is under the Apache License 2.0 (`assets/fonts/LICENSE`); converting the format is a permitted modification. Keep the licence with any copy you distribute.

## When a program still shows another font

- It was running when the font was installed: restart it.
- It runs as another user or on another computer (for example a server that renders for a thin client): install the font there.
- The program needs an exact style name: use `BC Sans` with the program's bold or italic setting rather than `BC Sans Bold`.
