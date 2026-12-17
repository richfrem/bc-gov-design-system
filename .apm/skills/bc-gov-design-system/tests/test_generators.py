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
from install_bc_sans_desktop import MANIFEST_NAME, prepare_fonts, uninstall  # noqa: E402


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
                json.dumps({"installed": [owned.name]}),
                encoding="utf-8",
            )
            self.assertEqual(uninstall(destination), 0)
            self.assertFalse(owned.exists())
            self.assertTrue(unrelated.exists())
            self.assertFalse((destination / MANIFEST_NAME).exists())


if __name__ == "__main__":
    unittest.main()
