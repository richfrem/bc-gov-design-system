#!/usr/bin/env python3
"""
Purpose: resolve, convert, check, and explicitly install BC Sans desktop fonts.
Inputs: consumer node_modules, explicit `--source` paths, and the target user
font directory. Dependencies: Python stdlib plus `source_resolver.py`; optional
`fc-cache` on Linux. No system-wide install is performed.
Usage: python install_bc_sans_desktop.py --project-root <root> --out <dir>
Index: user_font_dir, woff_to_sfnt, source_files, prepare_fonts, installed_fonts,
check, uninstall, main.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import struct
import sys
import tempfile
import zlib
from pathlib import Path
from typing import Optional

from source_resolver import ResolutionError, SourceResolver


FONT_SUFFIXES = {".woff", ".ttf", ".otf"}
MANIFEST_NAME = ".bc-sans-skill-manifest.json"


def user_font_dir() -> Path:
    system = platform.system()
    if system == "Darwin":
        return Path.home() / "Library" / "Fonts"
    if system == "Windows":
        return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Microsoft" / "Windows" / "Fonts"
    return Path.home() / ".local" / "share" / "fonts"


def woff_to_sfnt(data: bytes) -> bytes:
    """Decode a WOFF 1.0 file into its embedded TrueType/OpenType font."""
    if data[:4] != b"wOFF":
        raise ValueError("not a WOFF 1.0 file; WOFF2 requires an explicit approved converter")
    flavor, _length, table_count = struct.unpack(">4sIH", data[4:14])
    entries = []
    for index in range(table_count):
        tag, offset, compressed_length, original_length, checksum = struct.unpack(
            ">4sIIII", data[44 + index * 20 : 64 + index * 20]
        )
        raw = data[offset : offset + compressed_length]
        table = zlib.decompress(raw) if compressed_length < original_length else raw
        if len(table) != original_length:
            raise ValueError(f"table {tag!r}: expected {original_length} bytes, got {len(table)}")
        entries.append((tag, checksum, table))
    entries.sort(key=lambda entry: entry[0])
    power = 1 << (table_count.bit_length() - 1)
    header = struct.pack(
        ">4sHHHH",
        flavor,
        table_count,
        power * 16,
        power.bit_length() - 1,
        table_count * 16 - power * 16,
    )
    directory, body = b"", b""
    offset = 12 + 16 * table_count
    for tag, checksum, table in entries:
        directory += struct.pack(">4sIII", tag, checksum, offset, len(table))
        padded = table + b"\0" * ((4 - len(table) % 4) % 4)
        body += padded
        offset += len(padded)
    return header + directory + body


def source_files(explicit: list[Path], project_root: Path, official_root: Optional[Path]) -> tuple[list[Path], Optional[Path], str]:
    """Resolve approved desktop font candidates and their license evidence."""
    if explicit:
        files = []
        for path in explicit:
            resolved = path.resolve()
            if resolved.is_dir():
                files.extend(
                    candidate
                    for candidate in sorted(resolved.rglob("*"))
                    if candidate.is_file() and candidate.suffix.lower() in FONT_SUFFIXES | {".woff2"}
                )
            elif resolved.is_file():
                files.append(resolved)
            else:
                raise ResolutionError(f"Explicit BC Sans source does not exist: {resolved}")
        if not files:
            raise ResolutionError("Explicit BC Sans sources contain no supported font files.")
        license_path = next(
            (
                candidate
                for path in explicit
                for candidate in sorted(path.resolve().rglob("*") if path.resolve().is_dir() else path.resolve().parent.rglob("*"))
                if candidate.is_file() and candidate.stem.upper() in {"LICENSE", "LICENSE_OFL"}
            ),
            None,
        )
        return sorted(set(files)), license_path, "explicit source paths"

    resolver = SourceResolver(project_root, official_root)
    font_resource = resolver.resolve("bc-sans-fonts")
    license_resource = resolver.resolve("bc-sans-license")
    root = Path(font_resource.path)
    files = sorted(
        candidate
        for candidate in root.rglob("*")
        if candidate.is_file() and candidate.suffix.lower() in FONT_SUFFIXES | {".woff2"}
    )
    return files, Path(license_resource.path), (
        f"{font_resource.environment}: {font_resource.package} "
        f"{font_resource.version or 'unknown'} ({root})"
    )


def prepare_fonts(files: list[Path], output: Path) -> list[Path]:
    """Copy TTF/OTF or convert WOFF 1.0 candidates into one output directory."""
    output.mkdir(parents=True, exist_ok=True)
    prepared = []
    desktop_stems = {
        source.stem
        for source in files
        if source.suffix.lower() in {".ttf", ".otf"}
    }
    for source in files:
        suffix = source.suffix.lower()
        if suffix in {".ttf", ".otf"}:
            target = output / source.name
            shutil.copy2(source, target)
            print(f"OK    copied {source} -> {target}")
        elif suffix == ".woff":
            if source.stem in desktop_stems:
                print(f"SKIP  {source}: desktop-format source already resolved for {source.stem}")
                continue
            font = woff_to_sfnt(source.read_bytes())
            extension = ".otf" if font[:4] == b"OTTO" else ".ttf"
            target = output / f"{source.stem}{extension}"
            target.write_bytes(font)
            print(f"OK    converted {source} -> {target}")
        else:
            print(
                f"SKIP  {source}: WOFF2 conversion is not performed automatically; "
                "provide an approved TTF/OTF or WOFF 1.0 source.",
                file=sys.stderr,
            )
            continue
        prepared.append(target)
    if not prepared:
        raise ResolutionError("No desktop-compatible TTF/OTF fonts were resolved or converted.")
    return prepared


def installed_fonts(dest: Path) -> list[Path]:
    """List BC Sans desktop font candidates in one per-user directory."""
    if not dest.exists():
        return []
    return sorted(
        path
        for path in dest.iterdir()
        if path.is_file() and path.name.lower().startswith("bcsans-") and path.suffix.lower() in {".ttf", ".otf"}
    )


def check(dest: Path) -> int:
    """Report per-user BC Sans files without modifying the system."""
    files = installed_fonts(dest)
    if not files:
        print(f"INFO  BC Sans is not installed for the current user in {dest}")
        return 0
    for path in files:
        print(f"OK    {path}")
    return 0


def uninstall(dest: Path) -> int:
    """Remove only files named in this installer's ownership manifest."""
    manifest = dest / MANIFEST_NAME
    if not manifest.is_file():
        print(
            f"INFO  No {MANIFEST_NAME} exists in {dest}; refusing to delete fonts not "
            "recorded by this installer.",
            file=sys.stderr,
        )
        return 0
    try:
        names = json.loads(manifest.read_text(encoding="utf-8")).get("installed", [])
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL  Cannot read installer manifest {manifest}: {exc}", file=sys.stderr)
        return 1
    for name in names:
        path = dest / Path(name).name
        if path.is_file():
            path.unlink()
            print(f"OK    removed {path}")
    manifest.unlink()
    print("INFO  removed files recorded by this installer only")
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, action="append", default=[], help="Explicit file or directory source.")
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--official-root", type=Path)
    parser.add_argument("--out", type=Path, help="Write converted/copied desktop fonts here.")
    parser.add_argument("--install", action="store_true", help="Explicitly install into the current user's font folder.")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    actions = sum((args.install, args.uninstall, args.check))
    if actions > 1:
        parser.error("Choose one of --install, --uninstall, or --check.")
    destination = user_font_dir()
    if args.check:
        return check(destination)
    if args.uninstall:
        return uninstall(destination)

    temporary_path: Optional[Path] = None
    try:
        files, license_path, provenance = source_files(args.source, args.project_root, args.official_root)
        print(f"Source: {provenance}")
        if license_path:
            print(f"License: {license_path}")
        else:
            print(
                "WARN  No license file was found beside explicit sources; verify the font license "
                "before distributing or installing.",
                file=sys.stderr,
            )
        if args.out:
            output = args.out
        else:
            temporary_path = Path(tempfile.mkdtemp(prefix="bcsans-"))
            output = temporary_path
        prepared = prepare_fonts(files, output)
        if license_path:
            license_target = output / license_path.name
            if license_target.resolve() != license_path.resolve():
                shutil.copy2(license_path, license_target)
                print(f"OK    copied license -> {license_target}")

        if args.install:
            destination.mkdir(parents=True, exist_ok=True)
            installed = []
            for source in prepared:
                target = destination / source.name
                shutil.copy2(source, target)
                installed.append(target.name)
                print(f"OK    installed {target}")
            (destination / MANIFEST_NAME).write_text(
                json.dumps({"source": provenance, "installed": installed}, indent=2),
                encoding="utf-8",
            )
            if platform.system() == "Linux" and shutil.which("fc-cache"):
                result = os.spawnvp(os.P_WAIT, "fc-cache", ["fc-cache", "-f"])
                if result != 0:
                    print(f"WARN  fc-cache exited {result}; run it manually.", file=sys.stderr)
            print("INFO  restart desktop applications to pick up the font")
        if temporary_path and not args.install:
            print(f"INFO  converted fonts are in {output}")
        return 0
    except (OSError, ResolutionError, ValueError, zlib.error, struct.error) as exc:
        print(f"FAIL  {exc}", file=sys.stderr)
        return 1
    finally:
        if temporary_path and args.install:
            shutil.rmtree(temporary_path)


if __name__ == "__main__":
    sys.exit(main())
