#!/usr/bin/env python3
"""
install_bc_sans_desktop.py (CLI)
=====================================

Purpose:
    Make BC Sans available to desktop programs (Java clients such as the Oracle Forms Standalone
    Launcher, office apps) that cannot use web fonts. Converts the bundled WOFF 1.0 files in
    assets/fonts/ to TrueType/OpenType (standard library only: WOFF 1.0 is zlib-compressed sfnt
    tables) and, with --install, copies them to the current user's font folder.
    Never needs administrator rights; --uninstall removes only the files it installed.

Usage Examples:
    python3 scripts/install_bc_sans_desktop.py --out /tmp/bcsans-ttf        # convert only
    python3 scripts/install_bc_sans_desktop.py --install                    # convert and install for this user
    python3 scripts/install_bc_sans_desktop.py --check                      # is BC Sans installed?
    python3 scripts/install_bc_sans_desktop.py --uninstall

CLI Arguments:
    --out DIR      Write converted fonts here (default: a temporary folder)
    --install      Copy the converted fonts into the user font folder
                   (macOS ~/Library/Fonts, Linux ~/.local/share/fonts, Windows %LOCALAPPDATA%\\Microsoft\\Windows\\Fonts)
    --uninstall    Remove BCSans-*.ttf/.otf this script installed from that folder
    --check        Report which BC Sans files are installed

Output / exit codes:
    One line per font. 0 = success, 1 = a font failed to convert or install, 2 = usage.
    Restart programs (Java clients read fonts at start) after installing.

Licence:
    BC Sans is Apache-2.0 (assets/fonts/LICENSE); format conversion is a permitted modification.
"""

import argparse
import os
import platform
import shutil
import struct
import sys
import tempfile
import zlib
from pathlib import Path
from typing import List, Optional

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def user_font_dir() -> Path:
    """The per-user font folder for this platform."""
    system = platform.system()
    if system == "Darwin":
        return Path.home() / "Library" / "Fonts"
    if system == "Windows":
        return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Microsoft" / "Windows" / "Fonts"
    return Path.home() / ".local" / "share" / "fonts"


def woff_to_sfnt(data: bytes) -> bytes:
    """Decode a WOFF 1.0 file into the TrueType/OpenType bytes it wraps."""
    if data[:4] != b"wOFF":
        raise ValueError("not a WOFF 1.0 file")
    flavor, _length, num_tables = struct.unpack(">4sIH", data[4:14])
    entries = []
    for i in range(num_tables):
        tag, offset, comp_len, orig_len, checksum = struct.unpack(">4sIIII", data[44 + i * 20: 64 + i * 20])
        raw = data[offset: offset + comp_len]
        table = zlib.decompress(raw) if comp_len < orig_len else raw
        if len(table) != orig_len:
            raise ValueError(f"table {tag!r}: length {len(table)} != {orig_len}")
        entries.append((tag, checksum, table))
    entries.sort(key=lambda e: e[0])
    max_pow2 = 1 << (num_tables.bit_length() - 1)
    search_range = max_pow2 * 16
    header = struct.pack(">4sHHHH", flavor, num_tables, search_range, max_pow2.bit_length() - 1,
                         num_tables * 16 - search_range)
    offset = 12 + 16 * num_tables
    directory, body = b"", b""
    for tag, checksum, table in entries:
        directory += struct.pack(">4sIII", tag, checksum, offset, len(table))
        padded = table + b"\0" * ((4 - len(table) % 4) % 4)
        body += padded
        offset += len(padded)
    return header + directory + body


def convert(out: Path) -> List[Path]:
    """Convert every bundled BCSans-*.woff; return the written files."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for woff in sorted(FONTS.glob("BCSans-*.woff")):
        sfnt = woff_to_sfnt(woff.read_bytes())
        ext = ".otf" if sfnt[:4] == b"OTTO" else ".ttf"
        target = out / (woff.stem + ext)
        target.write_bytes(sfnt)
        written.append(target)
        print(f"OK    converted {woff.name} -> {target}")
    if not written:
        raise ValueError(f"no BCSans-*.woff in {FONTS}")
    return written


def main(argv: Optional[List[str]] = None) -> int:
    """Convert, install, check or uninstall."""
    ap = argparse.ArgumentParser(description="Install BC Sans for desktop programs (user font folder).")
    ap.add_argument("--out")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    dest = user_font_dir()
    installed = sorted(list(dest.glob("BCSans-*.ttf")) + list(dest.glob("BCSans-*.otf")))
    if args.check:
        for f in installed:
            print(f"OK    {f}")
        if not installed:
            print(f"INFO  BC Sans not installed in {dest}")
        return 0
    if args.uninstall:
        for f in installed:
            f.unlink()
            print(f"OK    removed {f}")
        return 0
    try:
        out = Path(args.out) if args.out else Path(tempfile.mkdtemp(prefix="bcsans-"))
        files = convert(out)
        if args.install:
            dest.mkdir(parents=True, exist_ok=True)
            for f in files:
                shutil.copy2(f, dest / f.name)
                print(f"OK    installed {dest / f.name}")
            if platform.system() == "Linux" and shutil.which("fc-cache"):
                os.system("fc-cache -f >/dev/null 2>&1")
            print("INFO  restart Java clients and other programs to pick up the font")
    except (OSError, ValueError, zlib.error, struct.error) as exc:
        print(f"FAIL  {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
