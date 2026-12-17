# BC Sans for desktop programs

Web modes use `@bcgov/bc-sans`. Desktop programs may need an approved TTF/OTF
source or a conversion from the package's WOFF 1.0 font.

## Resolve and inspect

```bash
python scripts/install_bc_sans_desktop.py \
  --project-root <consumer-root> \
  --out <output-folder>
```

The installer first resolves `@bcgov/bc-sans` from the consumer. It also accepts
one or more explicit `--source <file-or-directory>` paths. Prefer distributed
TTF/OTF when present. WOFF 1.0 is converted with the standard library; WOFF2 is
not automatically converted.

The script prints every source, copy/conversion, output, and license path. It
fails when no desktop-compatible font is available.

Before `--install`, every destination filename is preflighted. A different
existing font causes the whole installation to fail before any copy. An
identical pre-existing font is reused without taking ownership. The ownership
manifest records only files copied by this installer, with SHA-256 hashes.
Uninstall verifies the current hash and preserves changed or pre-existing files.

## Installation

`--install` explicitly writes to the current user's font directory. It never
installs system-wide and records an ownership manifest. `--uninstall` removes
only names recorded by that manifest.

```bash
python scripts/install_bc_sans_desktop.py --project-root <root> --install
python scripts/install_bc_sans_desktop.py --check
python scripts/install_bc_sans_desktop.py --uninstall
```

The host application must be restarted. Validate that the font reports as
`BC Sans`; Java and desktop clients use that family name.

## Platforms

- Conversion and `--check` use Python standard-library code.
- Windows per-user path: `%LOCALAPPDATA%\Microsoft\Windows\Fonts`
- macOS per-user path: `~/Library/Fonts`
- Linux per-user path: `~/.local/share/fonts`; `fc-cache` is attempted only if available.

This refactor validates conversion/check behavior with fixtures and official
archived font sources. It does not claim automated installation testing on
every operating system.

## Licensing

Preserve the license shipped with the authoritative font package/source. The
previous skill's Apache 2.0 claim for BC Sans was incorrect: official archived
font metadata/license evidence uses SIL Open Font License 1.1. The refactored
skill does not redistribute font binaries or a replacement license; the
installer copies the resolved package license when available.
