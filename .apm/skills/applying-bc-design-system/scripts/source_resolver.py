#!/usr/bin/env python3
"""
Purpose: resolve B.C. Design System resources without vendoring upstream data.
Inputs: consumer `--project-root`, optional explicit official root, project
`node_modules`, and detected official package trees. Dependencies: Python stdlib
and optional Node only for package-entry fallback.
Usage: python source_resolver.py --project-root <root> [--resource <key>]
Index: _read_json, _version, _version_tuple, detect_official_root, find_consumer_instructions,
_node_modules_ancestors,
_package_roots, SourceResolver.__init__, SourceResolver.environment,
SourceResolver._installed_package, SourceResolver._official_resource,
SourceResolver.resolve, SourceResolver.report, parse_css_tokens,
load_css_tokens, main. Public types: ResolutionError, Resource.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Optional


PACKAGE_NAMES = {
    "bc-sans": "@bcgov/bc-sans",
    "design-tokens": "@bcgov/design-tokens",
    "react-components": "@bcgov/design-system-react-components",
}


class ResolutionError(RuntimeError):
    """Represent a missing or invalid authoritative source."""


@dataclass(frozen=True)
class Resource:
    """Describe one resolved file or directory and its provenance."""

    resource: str
    path: str
    environment: str
    package: Optional[str] = None
    version: Optional[str] = None
    description: Optional[str] = None
    source_version: Optional[str] = None
    artifact_version: Optional[str] = None


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ResolutionError(f"Cannot read package metadata {path}: {exc}") from exc


def _version(package_root: Path) -> Optional[str]:
    manifest = package_root / "package.json"
    return str(_read_json(manifest).get("version")) if manifest.is_file() else None


def _version_tuple(value: str) -> tuple[int, ...]:
    """Return a numeric version tuple for minimum-version comparisons."""
    return tuple(int(part) for part in re.split(r"[.-]", value)[:3] if part.isdigit())


def detect_official_root(start: Path) -> Optional[Path]:
    """Find a checkout by structure, not by assumptions about the skill install path."""
    current = start.resolve()
    for candidate in (current, *current.parents):
        if (
            (candidate / "AGENTS.example.md").is_file()
            and (candidate / "packages" / "design-tokens" / "package.json").is_file()
            and (candidate / "packages" / "react-components" / "package.json").is_file()
        ):
            return candidate
    return None


def find_consumer_instructions(
    project_root: Path,
    official_root: Optional[Path] = None,
) -> Optional[Path]:
    """Find the existing consumer AGENTS.md without creating or overwriting one."""
    current = project_root.resolve()
    for candidate in (current, *current.parents):
        if official_root and current == official_root and candidate.parent == official_root.parent:
            break
        instructions = candidate / "AGENTS.md"
        if instructions.is_file():
            return instructions
        if official_root and candidate == official_root:
            break
    return None


def _node_modules_ancestors(project_root: Path) -> Iterable[Path]:
    current = project_root.resolve()
    for candidate in (current, *current.parents):
        yield candidate / "node_modules"


def _package_roots(project_root: Path, package_name: str) -> Iterable[Path]:
    scope, name = package_name.split("/", 1)
    seen: set[Path] = set()
    for node_modules in _node_modules_ancestors(project_root):
        direct = node_modules / scope / name
        if direct.is_dir() and direct.resolve() not in seen:
            seen.add(direct.resolve())
            yield direct

    # Package exports can hide package.json from require.resolve. Resolve an entry
    # where possible, then walk to the nearest manifest as a secondary pnpm/hoist path.
    try:
        result = subprocess.run(
            ["node", "-e", f"console.log(require.resolve('{package_name}'))"],
            cwd=project_root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return
    if result.returncode == 0 and result.stdout.strip():
        entry = Path(result.stdout.strip()).resolve()
        for candidate in (entry.parent, *entry.parents):
            manifest = candidate / "package.json"
            if manifest.is_file():
                data = _read_json(manifest)
                if data.get("name") == package_name and candidate.resolve() not in seen:
                    yield candidate
                break


class SourceResolver:
    """Resolve resources in an official checkout or consumer installation."""

    def __init__(
        self,
        project_root: Path,
        official_root: Optional[Path] = None,
        strict_generation: bool = False,
    ) -> None:
        self.project_root = project_root.resolve()
        self.official_root = (
            official_root.resolve() if official_root else detect_official_root(self.project_root)
        )
        self.strict_generation = strict_generation

    @property
    def environment(self) -> str:
        return "official-clone" if self.official_root else "installed-node-modules"

    def _installed_package(self, key: str) -> tuple[Path, str]:
        package_name = PACKAGE_NAMES[key]
        for root in _package_roots(self.project_root, package_name):
            if (root / "package.json").is_file():
                return root, _version(root) or "unknown"
        raise ResolutionError(
            f"Missing {package_name}. Install it in the consuming project, then rerun the "
            f"command. The skill does not install dependencies or fall back to bundled values."
        )

    def _try_installed_package(self, key: str) -> Optional[tuple[Path, str]]:
        """Return an installed package when present, otherwise continue to source-tree resolution."""
        try:
            return self._installed_package(key)
        except ResolutionError:
            return None

    def _official_resource(self, relative: str) -> Path:
        if not self.official_root:
            raise ResolutionError("The project root is not an official bcgov/design-system checkout.")
        path = self.official_root / relative
        if not path.exists():
            raise ResolutionError(f"Official resource is absent: {path}")
        return path

    def _resolve_design_tokens(self, key: str) -> Resource:
        """Resolve installed tokens first, or inspect/build official dist explicitly."""
        installed = self._try_installed_package("design-tokens")
        if installed:
            root, version = installed
            paths = {
                "design-tokens": root,
                "design-tokens-agents": root / "AGENTS.md",
                "design-tokens-css": root / "css" / "variables.css",
                "design-tokens-types": root / "js" / "index.d.ts",
            }
            path = paths[key]
            if not path.exists():
                description = (
                    "Version 5.1.0 or later is required for AGENTS.md guidance."
                    if key == "design-tokens-agents"
                    else "Verify the package contents and version."
                )
                raise ResolutionError(f"@bcgov/design-tokens {version} lacks {path}. {description}")
            return Resource(
                key,
                str(path),
                "installed-node-modules",
                PACKAGE_NAMES["design-tokens"],
                version,
                artifact_version=version,
            )

        if not self.official_root:
            self._installed_package("design-tokens")
        root = self._official_resource("packages/design-tokens/dist")
        source_manifest = self._official_resource("packages/design-tokens/package.json")
        source_version = _version(source_manifest.parent)
        artifact_version = _version(root)
        relative = {
            "design-tokens": "",
            "design-tokens-agents": "AGENTS.md",
            "design-tokens-css": "css/variables.css",
            "design-tokens-types": "js/index.d.ts",
        }[key]
        path = root / relative if relative else root
        if not path.exists():
            raise ResolutionError(f"Official token artifact is absent: {path}")
        mismatch = bool(source_version and artifact_version and source_version != artifact_version)
        description = None
        if mismatch:
            description = (
                f"Official checkout source version is {source_version}, while checked-in "
                f"dist metadata is {artifact_version}; a matching build or explicit source "
                "approval is required for release-quality generation."
            )
            if self.strict_generation:
                raise ResolutionError(description)
        return Resource(
            key,
            str(path),
            "official-clone",
            PACKAGE_NAMES["design-tokens"],
            artifact_version,
            description,
            source_version,
            artifact_version,
        )

    def resolve(self, key: str) -> Resource:
        """Resolve a stable logical resource key."""
        if key == "consumer-instructions":
            path = find_consumer_instructions(self.project_root, self.official_root)
            if not path:
                raise ResolutionError(
                    f"No consumer AGENTS.md was found from {self.project_root}. "
                    "The skill does not create or overwrite project instructions."
                )
            return Resource(key, str(path), "consumer-project", description="Existing consumer instructions")

        if key in {"project-instructions", "official-instructions"}:
            path = self._official_resource("AGENTS.example.md")
            return Resource(key, str(path), "official-clone", description="Official consumer instruction template")

        if key in {"design-tokens", "design-tokens-agents", "design-tokens-css", "design-tokens-types"}:
            return self._resolve_design_tokens(key)

        if key in {"react-components", "react-components-agents", "react-components-types", "react-components-stories", "react-components-style", "official-logo-svg"}:
            installed = self._try_installed_package("react-components")
            if installed:
                root, version = installed
                paths = {
                    "react-components": root,
                    "react-components-agents": root / "AGENTS.md",
                    "react-components-types": root / "dist" / "index.d.ts",
                    "react-components-style": root / "dist" / "style.css",
                    "react-components-stories": root / "src" / "stories",
                }
                if key == "official-logo-svg":
                    raise ResolutionError(
                        "An installed React package does not guarantee a distributable logo. "
                        "Provide an explicit approved visual asset path."
                    )
                path = paths[key]
                if path.exists():
                    return Resource(
                        key,
                        str(path),
                        "installed-node-modules",
                        PACKAGE_NAMES["react-components"],
                        version,
                        artifact_version=version,
                    )
                if key not in {"react-components-stories"}:
                    raise ResolutionError(
                        f"{PACKAGE_NAMES['react-components']} {version} lacks {path}; "
                        "version 0.9.0 or later is required for AGENTS.md guidance."
                    )
            if self.official_root:
                root = self._official_resource("packages/react-components")
                relative = {
                    "react-components": "",
                    "react-components-agents": "AGENTS.md",
                    "react-components-types": "dist/index.d.ts",
                    "react-components-stories": "src/stories",
                    "react-components-style": "dist/style.css",
                    "official-logo-svg": "src/assets/BCID_H_rgb_pos.svg",
                }[key]
                path = root / relative if relative else root
                if key in {"react-components-types", "react-components-style"} and not path.exists():
                    raise ResolutionError(
                        f"{path} is absent in this source checkout. Build the official package "
                        "when shipped declarations or CSS are required; the source was not modified."
                    )
                if not path.exists():
                    raise ResolutionError(f"Official React artifact is absent: {path}")
                return Resource(
                    key,
                    str(path),
                    "official-clone",
                    PACKAGE_NAMES["react-components"],
                    _version(root),
                    artifact_version=_version(root),
                )
            self._installed_package("react-components")

        if key.startswith("bc-sans"):
            root, version = self._installed_package("bc-sans")
            paths = {
                "bc-sans": root,
                "bc-sans-css": root / "css" / "BC_Sans.css",
            }
            path = paths.get(key, root)
            if key == "bc-sans-fonts":
                candidates = sorted(
                    path
                    for path in root.rglob("*")
                    if path.is_file() and path.suffix.lower() in {".woff", ".woff2", ".ttf", ".otf"}
                )
                if not candidates:
                    raise ResolutionError(f"No supported BC Sans font files found under {root}.")
                return Resource(
                    key,
                    str(candidates[0].parent),
                    "installed-node-modules",
                    PACKAGE_NAMES["bc-sans"],
                    version,
                    f"{len(candidates)} font files",
                )
            if key == "bc-sans-license":
                licenses = sorted(
                    path for path in root.rglob("*") if path.is_file() and path.stem.upper() in {"LICENSE", "LICENSE_OFL"}
                )
                if not licenses:
                    raise ResolutionError(f"No BC Sans license file found under {root}.")
                path = licenses[0]
            if not path.exists():
                raise ResolutionError(f"{PACKAGE_NAMES['bc-sans']} {version} has no required artifact {path}.")
            return Resource(key, str(path), "installed-node-modules", PACKAGE_NAMES["bc-sans"], version)

        raise ResolutionError(f"Unknown resource key: {key}")

    def report(self) -> dict:
        """Return resolved or unavailable information for every stable resource key."""
        keys = [
            "project-instructions",
            "consumer-instructions",
            "official-instructions",
            "design-tokens",
            "design-tokens-agents",
            "design-tokens-css",
            "design-tokens-types",
            "react-components",
            "react-components-agents",
            "react-components-types",
            "react-components-stories",
            "react-components-style",
            "official-logo-svg",
            "bc-sans",
            "bc-sans-css",
            "bc-sans-fonts",
            "bc-sans-license",
        ]
        resources: dict[str, dict] = {}
        for key in keys:
            try:
                resources[key] = {"available": True, **asdict(self.resolve(key))}
            except ResolutionError as exc:
                resources[key] = {"available": False, "error": str(exc)}
        return {
            "projectRoot": str(self.project_root),
            "officialRoot": str(self.official_root) if self.official_root else None,
            "environment": self.environment,
            "resources": resources,
        }


def parse_css_tokens(css: str) -> dict[str, str]:
    """Parse generated CSS custom properties, retaining official names."""
    return {name: value.strip() for name, value in re.findall(r"--([a-zA-Z0-9-]+)\s*:\s*([^;]+);", css)}


def load_css_tokens(path: Path) -> dict[str, str]:
    try:
        return parse_css_tokens(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ResolutionError(f"Cannot read token CSS {path}: {exc}") from exc


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--official-root", type=Path)
    parser.add_argument("--resource")
    parser.add_argument(
        "--strict-generation",
        action="store_true",
        help="Reject mismatched official source/build versions for generated output.",
    )
    parser.add_argument("--tokens-json", action="store_true", help="Print parsed official token values as JSON.")
    parser.add_argument("--required", action="store_true", help="Exit non-zero when requested resource is missing.")
    args = parser.parse_args(argv)

    resolver = SourceResolver(args.project_root, args.official_root, args.strict_generation)
    try:
        if args.tokens_json:
            resource = resolver.resolve("design-tokens-css")
            payload = {
                "provenance": asdict(resource),
                "tokens": load_css_tokens(Path(resource.path)),
            }
        elif args.resource:
            payload = asdict(resolver.resolve(args.resource))
        else:
            payload = resolver.report()
    except ResolutionError as exc:
        print(f"source resolver: {exc}", file=sys.stderr)
        return 2 if args.required else 1
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
