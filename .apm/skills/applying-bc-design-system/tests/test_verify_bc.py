"""Regression tests for the authoritative static verifier."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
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

    def test_pptx_binary_is_not_decoded_as_text(self) -> None:
        """A PPTX target is inspected as a ZIP and never decoded as UTF-8."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            deck = root / "fixture.pptx"
            tokens = root / "variables.css"
            tokens.write_text(TOKEN_FIXTURE, encoding="utf-8")
            with zipfile.ZipFile(deck, "w") as archive:
                archive.writestr(
                    "ppt/slides/slide1.xml",
                    (
                        '<p:sld xmlns:p="http://schemas.openxmlformats.org/'
                        'presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/'
                        'drawingml/2006/main"><a:t>Example slide</a:t></p:sld>'
                    ),
                )
                archive.writestr("ppt/slides/_rels/slide1.xml.rels", "<Relationships/>")
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--mode",
                    "pptx",
                    "--target",
                    str(deck),
                    "--tokens-css",
                    str(tokens),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            payload = json.loads(result.stdout)
            messages = [issue["message"] for issue in payload["issues"]]
            self.assertFalse(any("No supported source files" in message for message in messages))
            self.assertFalse(any("Cannot read text" in message for message in messages))

    def test_pptx_rejects_svg_bytes_disguised_as_png(self) -> None:
        """A PNG relationship must reference actual PNG bytes, not SVG text."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            deck = root / "fixture.pptx"
            tokens = root / "variables.css"
            tokens.write_text(TOKEN_FIXTURE, encoding="utf-8")
            with zipfile.ZipFile(deck, "w") as archive:
                archive.writestr(
                    "ppt/slides/slide1.xml",
                    (
                        '<p:sld xmlns:p="http://schemas.openxmlformats.org/'
                        'presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/'
                        'drawingml/2006/main"><a:t>Example slide</a:t></p:sld>'
                    ),
                )
                archive.writestr("ppt/media/image.png", "<svg/>")
                archive.writestr(
                    "ppt/slides/_rels/slide1.xml.rels",
                    (
                        '<Relationships xmlns="http://schemas.openxmlformats.org/'
                        'package/2006/relationships">'
                        '<Relationship Target="../media/image.png"/></Relationships>'
                    ),
                )
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--mode",
                    "pptx",
                    "--target",
                    str(deck),
                    "--tokens-css",
                    str(tokens),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            payload = json.loads(result.stdout)
            self.assertTrue(
                any("Invalid PNG image target" in issue["message"] for issue in payload["issues"])
            )

    def test_react_accepts_documented_ssr_and_style_exports(self) -> None:
        """Documented React root, SSR, and stylesheet entries are allowed."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "node_modules/@bcgov/design-system-react-components"
            (package / "dist").mkdir(parents=True)
            (package / "package.json").write_text(
                '{"name":"@bcgov/design-system-react-components","version":"0.9.1"}',
                encoding="utf-8",
            )
            (package / "AGENTS.md").write_text("# Rules", encoding="utf-8")
            (package / "dist/index.d.ts").write_text("export declare const Button: unknown;", encoding="utf-8")
            tokens = root / "variables.css"
            tokens.write_text(TOKEN_FIXTURE, encoding="utf-8")
            source = root / "fixture.tsx"
            source.write_text(
                'import "@bcgov/bc-sans/css/BC_Sans.css";\n'
                'import "@bcgov/design-system-react-components/style.css";\n'
                'import { Button } from "@bcgov/design-system-react-components/ssr";',
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--mode",
                    "react",
                    "--target",
                    str(source),
                    "--project-root",
                    str(root),
                    "--tokens-css",
                    str(tokens),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            payload = json.loads(result.stdout)
            self.assertEqual(payload["issues"], [], result.stdout)

    def test_react_rejects_undocumented_deep_import(self) -> None:
        """Unsupported deep component imports remain a verifier finding."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "node_modules/@bcgov/design-system-react-components"
            (package / "dist").mkdir(parents=True)
            (package / "package.json").write_text(
                '{"name":"@bcgov/design-system-react-components","version":"0.9.1"}',
                encoding="utf-8",
            )
            (package / "AGENTS.md").write_text("# Rules", encoding="utf-8")
            (package / "dist/index.d.ts").write_text("export declare const Button: unknown;", encoding="utf-8")
            tokens = root / "variables.css"
            tokens.write_text(TOKEN_FIXTURE, encoding="utf-8")
            source = root / "fixture.tsx"
            source.write_text(
                'import "@bcgov/bc-sans/css/BC_Sans.css";\n'
                'import { Button } from "@bcgov/design-system-react-components/dist/Button";',
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--mode",
                    "react",
                    "--target",
                    str(source),
                    "--project-root",
                    str(root),
                    "--tokens-css",
                    str(tokens),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            payload = json.loads(result.stdout)
            self.assertTrue(payload["issues"])


if __name__ == "__main__":
    unittest.main()
