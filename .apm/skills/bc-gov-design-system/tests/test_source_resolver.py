"""Tests for official-checkout and installed-package source resolution."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

from source_resolver import ResolutionError, SourceResolver, load_css_tokens  # noqa: E402


class SourceResolverTest(unittest.TestCase):
    """Verify stable resource lookup without relying on sibling clones."""

    def test_resolves_official_checkout_and_reports_version_mismatch(self) -> None:
        """Official checkout evidence reports stale dist metadata instead of hiding it."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "packages/design-tokens/dist/css").mkdir(parents=True)
            (root / "packages/design-tokens/dist/js").mkdir(parents=True)
            (root / "packages/react-components").mkdir(parents=True)
            (root / "AGENTS.example.md").write_text("# Rules", encoding="utf-8")
            (root / "packages/design-tokens/package.json").write_text('{"name":"design-tokens","version":"5.1.0"}', encoding="utf-8")
            (root / "packages/design-tokens/dist/package.json").write_text('{"name":"@bcgov/design-tokens","version":"5.0.0"}', encoding="utf-8")
            (root / "packages/design-tokens/dist/AGENTS.md").write_text("# Tokens", encoding="utf-8")
            (root / "packages/design-tokens/dist/css/variables.css").write_text(":root { --theme-blue-100: #013366; }", encoding="utf-8")
            (root / "packages/design-tokens/dist/js/index.d.ts").write_text("export declare const x: string;", encoding="utf-8")
            (root / "packages/react-components/package.json").write_text('{"name":"@bcgov/design-system-react-components","version":"0.9.1"}', encoding="utf-8")

            resource = SourceResolver(root).resolve("design-tokens-css")
            self.assertEqual(resource.environment, "official-clone")
            self.assertIn("5.1.0", resource.description or "")
            self.assertIn("5.0.0", resource.version or "")

    def test_resolves_consumer_node_modules(self) -> None:
        """Installed consumer packages use their local node_modules paths."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "node_modules/@bcgov/design-tokens"
            (package / "css").mkdir(parents=True)
            (package / "package.json").write_text('{"name":"@bcgov/design-tokens","version":"5.1.0"}', encoding="utf-8")
            (package / "AGENTS.md").write_text("# Rules", encoding="utf-8")
            (package / "css/variables.css").write_text(":root { --theme-blue-100: #013366; }", encoding="utf-8")

            resource = SourceResolver(root).resolve("design-tokens-css")
            self.assertEqual(resource.environment, "installed-node-modules")
            self.assertEqual(resource.version, "5.1.0")
            self.assertEqual(load_css_tokens(Path(resource.path))["theme-blue-100"], "#013366")

    def test_missing_dependency_fails_clearly(self) -> None:
        """No silent fallback is used when the package is absent."""
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ResolutionError, "Install it in the consuming project"):
                SourceResolver(Path(directory)).resolve("design-tokens-css")

    def test_report_contains_unavailable_resources(self) -> None:
        """A full report distinguishes available and unavailable logical resources."""
        with tempfile.TemporaryDirectory() as directory:
            report = SourceResolver(Path(directory)).report()
            self.assertFalse(report["resources"]["design-tokens-css"]["available"])
            self.assertIsInstance(report["resources"], dict)


if __name__ == "__main__":
    unittest.main()
