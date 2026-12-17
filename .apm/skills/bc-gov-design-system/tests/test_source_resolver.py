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

    def test_strict_generation_rejects_official_dist_mismatch(self) -> None:
        """Release generators fail rather than consume stale official build output."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "packages/design-tokens/dist/css").mkdir(parents=True)
            (root / "packages/react-components").mkdir(parents=True)
            (root / "AGENTS.example.md").write_text("# Rules", encoding="utf-8")
            (root / "packages/design-tokens/package.json").write_text(
                '{"name":"design-tokens","version":"5.1.0"}',
                encoding="utf-8",
            )
            (root / "packages/design-tokens/dist/package.json").write_text(
                '{"name":"@bcgov/design-tokens","version":"5.0.0"}',
                encoding="utf-8",
            )
            (root / "packages/design-tokens/dist/css/variables.css").write_text(
                ":root { --theme-blue-100: #013366; }",
                encoding="utf-8",
            )
            (root / "packages/react-components/package.json").write_text(
                '{"name":"@bcgov/design-system-react-components","version":"0.9.1"}',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ResolutionError, "matching build"):
                SourceResolver(root, strict_generation=True).resolve("design-tokens-css")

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

    def test_official_checkout_can_resolve_external_bc_sans(self) -> None:
        """Official source discovery does not disable external package resolution."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "packages/design-tokens").mkdir(parents=True)
            (root / "packages/react-components").mkdir(parents=True)
            (root / "node_modules/@bcgov/bc-sans/css").mkdir(parents=True)
            (root / "AGENTS.example.md").write_text("# Rules", encoding="utf-8")
            (root / "packages/design-tokens/package.json").write_text(
                '{"name":"design-tokens","version":"5.1.0"}',
                encoding="utf-8",
            )
            (root / "packages/react-components/package.json").write_text(
                '{"name":"@bcgov/design-system-react-components","version":"0.9.1"}',
                encoding="utf-8",
            )
            package = root / "node_modules/@bcgov/bc-sans"
            (package / "package.json").write_text(
                '{"name":"@bcgov/bc-sans","version":"2.1.2"}',
                encoding="utf-8",
            )
            (package / "css/BC_Sans.css").write_text("@font-face {}", encoding="utf-8")

            resource = SourceResolver(root).resolve("bc-sans-css")
            self.assertEqual(resource.environment, "installed-node-modules")
            self.assertTrue(resource.path.endswith("BC_Sans.css"))

    def test_consumer_instructions_do_not_escape_official_root(self) -> None:
        """A nested official checkout cannot inherit an unrelated ancestor AGENTS.md."""
        with tempfile.TemporaryDirectory() as directory:
            outer = Path(directory)
            root = outer / "design-system"
            (root / "packages/design-tokens").mkdir(parents=True)
            (root / "packages/react-components").mkdir(parents=True)
            (outer / "AGENTS.md").write_text("# Unrelated", encoding="utf-8")
            (root / "AGENTS.example.md").write_text("# Official", encoding="utf-8")
            (root / "packages/design-tokens/package.json").write_text(
                '{"name":"design-tokens","version":"5.1.0"}',
                encoding="utf-8",
            )
            (root / "packages/react-components/package.json").write_text(
                '{"name":"@bcgov/design-system-react-components","version":"0.9.1"}',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ResolutionError, "No consumer AGENTS.md"):
                SourceResolver(root).resolve("consumer-instructions")

    def test_unrelated_consumer_resolves_existing_instructions(self) -> None:
        """A normal consumer resolves its own AGENTS.md without overwriting it."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "AGENTS.md").write_text("# Consumer", encoding="utf-8")
            resource = SourceResolver(root).resolve("consumer-instructions")
            self.assertEqual(Path(resource.path), root / "AGENTS.md")
            self.assertEqual(resource.description, "Existing consumer instructions")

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
