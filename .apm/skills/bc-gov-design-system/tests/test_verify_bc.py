"""Regression tests for the authoritative static verifier."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "verify_bc.py"
TOKEN_FIXTURE = """
:root {
  --surface-color-primary-default: #013366;
  --surface-color-border-active: #2e5dd7;
  --typography-color-primary: #2d2d2d;
  --typography-color-primary-invert: #ffffff;
  --surface-color-background-light-gray: #faf9f8;
}
"""


class VerifyBcTest(unittest.TestCase):
    """Exercise mode-specific checks without requiring consumer package installation."""

    def audit(self, contents: str, mode: str = "core", suffix: str = ".html") -> tuple[int, list[dict]]:
        """Run the verifier against isolated source and token fixtures."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / f"fixture{suffix}"
            tokens = root / "variables.css"
            source.write_text(contents, encoding="utf-8")
            tokens.write_text(TOKEN_FIXTURE, encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--mode",
                    mode,
                    "--target",
                    str(source),
                    "--tokens-css",
                    str(tokens),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            payload = json.loads(result.stdout)
            return result.returncode, payload["issues"]

    def test_core_rejects_raw_colours_and_accepts_tokens(self) -> None:
        """Core mode rejects literal implementation colours but accepts variables."""
        prefix = '<style>/* @bcgov/bc-sans/css/BC_Sans.css */'
        for colour in ("rgb(1,2,3)", "hsl(1,2%,3%)", "navy", "#123456"):
            code, _issues = self.audit(prefix + f"p {{color:{colour}}}</style>")
            self.assertEqual(code, 1, colour)
        code, issues = self.audit(prefix + "p {color:var(--typography-color-primary)}</style>")
        self.assertEqual(code, 0, issues)

    def test_oracle_mode_is_supported(self) -> None:
        """The advertised Oracle route runs through the same verifier."""
        code, issues = self.audit("<Module><ObjectLibrary Name=\"TEST\"/></Module>", "oracle-forms", ".xml")
        self.assertEqual(code, 0, issues)

    def test_pptx_generator_must_resolve_tokens(self) -> None:
        """PowerPoint checks reject a generator with no resolver integration."""
        code, issues = self.audit('const C = { navy: "013366" };', "pptx", ".js")
        self.assertEqual(code, 1)
        self.assertTrue(any("PowerPoint generator" in issue["message"] for issue in issues))

    def test_token_source_is_reported(self) -> None:
        """JSON output records the explicit token evidence used by the check."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "fixture.html"
            tokens = root / "variables.css"
            source.write_text('<style>@font-face {font-family:"BC Sans"} p {color:var(--typography-color-primary)}</style>', encoding="utf-8")
            tokens.write_text(TOKEN_FIXTURE, encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--mode",
                    "core",
                    "--target",
                    str(source),
                    "--tokens-css",
                    str(tokens),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            payload = json.loads(result.stdout)
            self.assertIn(str(tokens), payload["tokenSource"])


if __name__ == "__main__":
    unittest.main()
