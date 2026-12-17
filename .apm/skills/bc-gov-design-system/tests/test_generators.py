"""Tests for token compatibility, Oracle Forms, and desktop-font adapters."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

from generate_compatibility_tokens import ALIASES, generate  # noqa: E402
from generate_oracle_forms_theme import main as generate_forms  # noqa: E402
from install_bc_sans_desktop import (  # noqa: E402
    MANIFEST_NAME,
    install_prepared,
    prepare_fonts,
    sha256_file,
    uninstall,
)


TOKEN_VALUES = {
    "surface-color-secondary-default": "#ffffff",
    "typography-color-primary": "#2d2d2d",
    "surface-color-background-white": "#ffffff",
    "typography-color-secondary": "#474543",
    "typography-font-size-small-body": "0.875rem",
    "surface-color-background-light-gray": "#faf9f8",
    "typography-font-size-body": "1rem",
    "surface-color-forms-disabled": "#edebe9",
    "typography-color-disabled": "#9f9d9c",
    "surface-color-primary-button-default": "#013366",
    "typography-color-primary-invert": "#ffffff",
    "surface-color-primary-default": "#013366",
    "surface-color-secondary-button-default": "#ffffff",
    "surface-color-primary-danger-button-default": "#ce3e39",
    "support-surface-color-info": "#f7f9fc",
    "surface-color-border-active": "#2e5dd7",
    "support-border-color-info": "#053662",
    "support-surface-color-success": "#f6fff8",
    "support-border-color-success": "#42814a",
    "support-surface-color-warning": "#fef1d8",
    "support-surface-color-danger": "#f4e1e2",
    "typography-color-danger": "#ce3e39",
    "typography-font-size-h4": "1.5rem",
    "typography-font-size-h3": "1.75rem",
    "theme-gray-110": "#252423",
    "theme-gray-white": "#ffffff",
    "layout-border-radius-large": "6px",
    "layout-margin-huge": "3.5rem",
    "layout-margin-xlarge": "2rem",
}


class GeneratorTest(unittest.TestCase):
    """Exercise generated output without copied skill assets."""

    def test_compatibility_aliases_reference_official_variables(self) -> None:
        """Legacy aliases are generated references, not a parallel value table."""
        tokens = {
            **TOKEN_VALUES,
            **{
                source: "#ffffff" if "color" in source else "1rem"
                for source in ALIASES.values()
                if source and "calc(" not in source and "var(" not in source and not source.endswith("px")
            },
        }
        output = generate(tokens, "fixture")
        self.assertIn("--color-brand-primary: var(--surface-color-primary-default);", output)
        self.assertNotIn("#013366", output)
        self.assertIn("Generated compatibility aliases", output)

    def test_oracle_generator_uses_explicit_authoritative_css(self) -> None:
        """Oracle output records provenance and contains all adapter artifacts."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            css = root / "variables.css"
            output = root / "forms"
            css.write_text(
                ":root {\n"
                + "\n".join(f"  --{name}: {value};" for name, value in TOKEN_VALUES.items())
                + "\n}\n",
                encoding="utf-8",
            )
            exit_code = generate_forms(["--css", str(css), "--out", str(output)])
            self.assertEqual(exit_code, 0)
            self.assertEqual(len(list(output.iterdir())), 3)
            self.assertIn(str(css), (output / "bcds_theme_mapping.md").read_text(encoding="utf-8"))

    def test_font_preparation_prefers_no_conversion_for_ttf(self) -> None:
        """Already-desktop font files are copied and reported."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "BCSans-Regular.ttf"
            source.write_bytes(b"font fixture")
            output = root / "out"
            files = prepare_fonts([source], output)
            self.assertEqual(files, [output / source.name])
            self.assertEqual(files[0].read_bytes(), b"font fixture")

    def test_uninstall_removes_only_manifest_entries(self) -> None:
        """Ownership records protect fonts installed outside this script."""
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory)
            owned = destination / "BCSans-Owned.ttf"
            unrelated = destination / "BCSans-Other.ttf"
            owned.write_bytes(b"owned")
            unrelated.write_bytes(b"other")
            (destination / MANIFEST_NAME).write_text(
                json.dumps(
                    {
                        "files": [
                            {"name": owned.name, "sha256": sha256_file(owned)}
                        ]
                    }
                ),
                encoding="utf-8",
            )
            self.assertEqual(uninstall(destination), 0)
            self.assertFalse(owned.exists())
            self.assertTrue(unrelated.exists())
            self.assertFalse((destination / MANIFEST_NAME).exists())

    def test_install_reuses_identical_preexisting_font_without_ownership(self) -> None:
        """An identical pre-existing font remains unmanaged and uninstall-safe."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "candidate/BCSans-Regular.ttf"
            destination = root / "fonts"
            source.parent.mkdir()
            destination.mkdir()
            source.write_bytes(b"same font")
            target = destination / source.name
            target.write_bytes(b"same font")

            installed = install_prepared([source], destination, "fixture")
            self.assertEqual(installed, [])
            self.assertTrue(target.exists())
            self.assertEqual(
                json.loads((destination / MANIFEST_NAME).read_text(encoding="utf-8"))["files"],
                [],
            )

    def test_install_refuses_conflicting_preexisting_font_before_copying(self) -> None:
        """A filename conflict prevents every install in the preflight batch."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "candidate/BCSans-Regular.ttf"
            second = root / "candidate/BCSans-Bold.ttf"
            destination = root / "fonts"
            first.parent.mkdir()
            destination.mkdir()
            first.write_bytes(b"candidate regular")
            second.write_bytes(b"candidate bold")
            (destination / first.name).write_bytes(b"pre-existing regular")

            with self.assertRaisesRegex(Exception, "Refusing to overwrite"):
                install_prepared([first, second], destination, "fixture")
            self.assertFalse((destination / second.name).exists())
            self.assertEqual((destination / first.name).read_bytes(), b"pre-existing regular")
            self.assertFalse((destination / MANIFEST_NAME).exists())

    def test_uninstall_preserves_replaced_owned_file(self) -> None:
        """A changed file is no longer assumed to be the installer's property."""
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory)
            font = destination / "BCSans-Changed.ttf"
            font.write_bytes(b"original")
            (destination / MANIFEST_NAME).write_text(
                json.dumps(
                    {
                        "files": [
                            {"name": font.name, "sha256": sha256_file(font)}
                        ]
                    }
                ),
                encoding="utf-8",
            )
            font.write_bytes(b"replacement")
            self.assertEqual(uninstall(destination), 0)
            self.assertTrue(font.exists())


if __name__ == "__main__":
    unittest.main()
