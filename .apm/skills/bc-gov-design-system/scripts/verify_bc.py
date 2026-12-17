#!/usr/bin/env python3
"""
Purpose: statically validate B.C. Design System adapters and generated output.
Inputs: target path, mode, consumer project root, optional official root, and
resolved token CSS. Dependencies: Python stdlib plus `source_resolver.py`;
`markitdown` is optional for PPTX text extraction.
Usage: python verify_bc.py --mode <mode> --project-root <root> --target <path>
Index: IssueLog, mask_comments, collect_text_files, collect_pptx_files,
resolve_evidence, check_common, check_core, check_react, check_blazor,
check_sharepoint, check_pptx, check_oracle_forms,
parse_arguments, main.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from typing import Callable

from source_resolver import ResolutionError, SourceResolver, load_css_tokens


MODES = ["core", "react", "blazor", "pptx", "sharepoint", "oracle-forms"]
COMMON_TOKEN_NAMES = {
    "surface-color-primary-default",
    "surface-color-border-active",
    "typography-color-primary",
    "typography-color-primary-invert",
    "surface-color-background-light-gray",
}


class IssueLog:
    """Collect line-addressable static verification findings."""

    def __init__(self) -> None:
        """Initialize an empty finding list."""
        self.issues: list[dict[str, object]] = []

    def add(self, path: Path, text: str, position: int, message: str, severity: str = "error") -> None:
        """Record one finding with a 1-based source line."""
        self.issues.append(
            {
                "file": str(path),
                "line": text.count("\n", 0, position) + 1,
                "severity": severity,
                "message": message,
            }
        )

    def find(
        self,
        path: Path,
        text: str,
        pattern: str,
        message: str,
        flags: int = 0,
        severity: str = "error",
    ) -> None:
        """Record each regex match as a finding."""
        for match in re.finditer(pattern, text, flags):
            self.add(path, text, match.start(), message, severity)

    def require(self, path: Path, text: str, condition: bool, message: str) -> None:
        """Record an error at the start of a document when a requirement is absent."""
        if not condition:
            self.add(path, text, 0, message)

    def has_errors(self) -> bool:
        """Return whether any finding is release-blocking."""
        return any(issue["severity"] == "error" for issue in self.issues)


def mask_comments(text: str) -> str:
    """Replace comment contents with spaces while preserving character offsets."""
    return re.sub(
        r"/\*[\s\S]*?\*/|<!--[\s\S]*?-->",
        lambda match: " " * len(match.group()),
        text,
    )


def collect_text_files(target: Path, log: IssueLog) -> dict[Path, str]:
    """Read supported target files while excluding generated dependency folders."""
    suffixes = {
        ".html",
        ".htm",
        ".aspx",
        ".razor",
        ".cshtml",
        ".css",
        ".js",
        ".jsx",
        ".ts",
        ".tsx",
        ".py",
        ".pld",
        ".xml",
    }
    paths = (
        [
            path
            for path in target.rglob("*")
            if path.is_file()
            and path.suffix.lower() in suffixes
            and not any(part in path.parts for part in ("node_modules", "bin", "obj", ".git"))
        ]
        if target.is_dir()
        else ([] if target.suffix.lower() == ".pptx" else [target])
    )
    texts: dict[Path, str] = {}
    for path in paths:
        try:
            texts[path] = path.read_text(encoding="utf-8")
        except (UnicodeError, OSError) as exc:
            log.add(path, "", 0, f"Cannot read text: {exc}")
    if not paths and not collect_pptx_files(target):
        log.add(target, "", 0, "No supported source files found")
    return texts


def collect_pptx_files(target: Path) -> list[Path]:
    """Return PowerPoint binaries without attempting UTF-8 decoding."""
    if target.suffix.lower() == ".pptx":
        return [target]
    return list(target.rglob("*.pptx")) if target.is_dir() else []


def resolve_evidence(args: argparse.Namespace) -> tuple[dict[str, str], str]:
    """Resolve token evidence and React package instructions for the selected mode."""
    resolver = SourceResolver(args.project_root, args.official_root)
    if args.tokens_css:
        token_path = args.tokens_css.resolve()
        provenance = f"explicit source: {token_path}"
    else:
        resource = resolver.resolve("design-tokens-css")
        token_path = Path(resource.path)
        provenance = f"{resource.environment}: {token_path}"
    tokens = load_css_tokens(token_path)
    absent = sorted(COMMON_TOKEN_NAMES - tokens.keys())
    if absent:
        raise ResolutionError(f"Token source lacks required names: {', '.join(absent)} ({provenance})")
    if args.mode == "react":
        resolver.resolve("react-components-agents")
        resolver.resolve("react-components-types")
    return tokens, provenance


def check_common(texts: dict[Path, str], log: IssueLog) -> None:
    """Apply cross-mode copy, symbol, and logo checks."""
    for path, text in texts.items():
        log.find(path, text, r"[\U0001f300-\U0001faff\u2600-\u27bf]", "Unicode emoji or symbol: use an approved icon")
        for match in re.finditer(r"<(h[1-6]|button)\b[^>]*>([^<>]+)</\1\s*>", text, re.I):
            cleaned = re.sub(
                r"\b(?:BC|B\.C\.|GCPE|TDD|ID|URL|PDF|FAQ|SPFx|ARIA|WCAG|HTML|CSS)\b",
                "",
                match.group(2),
            )
            words = re.findall(r"\b[A-Za-z]+\b", cleaned)
            if len(words) >= 2 and all(word[0].isupper() for word in words):
                log.add(path, text, match.start(), "Possible title case label; review sentence case", "warning")
        for match in re.finditer(r"<img\b[^>]*bc-logo[^>]*>", text, re.I):
            if not re.search(r'alt\s*=\s*["\']Government of British Columbia["\']', match.group(), re.I):
                log.add(path, text, match.start(), "BC logo needs the prescribed alt text")


def _check_core_assets(texts: dict[Path, str], root: Path, log: IssueLog) -> None:
    """Verify relative web/font/logo references in a core target."""
    pattern = (
        r"url\(\s*[\"']?([^\s)\"']+)[\"']?\s*\)"
        r"|(?:src|href)\s*=\s*[\"']([^\"']+\.(?:png|svg|woff2?|ttf|otf))[\"']"
    )
    for path, text in texts.items():
        for match in re.finditer(pattern, text, re.I):
            url = (match.group(1) or match.group(2)).split("?")[0].split("#")[0]
            if re.match(r"^(?:https?:|data:|//)", url, re.I):
                continue
            resolved = root / url.lstrip("/") if url.startswith("/") else path.parent / url
            if not resolved.is_file():
                log.add(path, text, match.start(), f"Asset not found: {url}")


def check_core(
    args: argparse.Namespace,
    texts: dict[Path, str],
    combined: str,
    log: IssueLog,
) -> None:
    """Check framework-neutral CSS, assets, colours, and full-page content."""
    log.require(
        args.target,
        combined,
        bool(
            re.search(
                r"@bcgov/bc-sans/css/BC_Sans\.css|@bcgov/design-tokens/css/variables\.css|@font-face[\s\S]*?BC Sans",
                combined,
                re.I,
            )
        ),
        "Resolve BC Sans and import the installed @bcgov packages or an approved host integration.",
    )
    _check_core_assets(texts, args.target if args.target.is_dir() else args.target.parent, log)
    for path, text in texts.items():
        scan_text = mask_comments(text)
        for match in re.finditer(r"#[\da-fA-F]{3,8}\b", scan_text):
            start = scan_text.rfind("{", 0, match.start())
            end = scan_text.rfind("}", 0, match.start())
            line = scan_text[scan_text.rfind("\n", 0, match.start()) + 1 : match.start()]
            if re.search(r"--[\w-]+\s*:", line):
                continue
            if re.search(r'(?:href|id)\s*=\s*["\']$', line):
                continue
            if re.search(r"url\(\s*[\"']?[^)]*$", scan_text[: match.start()], re.I):
                continue
            if start > end or re.search(r'style\s*=\s*["\'][^"\']*$', line):
                log.add(path, text, match.start(), "Raw colour outside an authoritative token declaration")
        log.find(
            path,
            scan_text,
            r"(?<![-\w])(?:color|background(?:-color)?|border(?:-color)?|outline(?:-color)?|fill|stroke)\s*:\s*[^;{}]*(?:\brgb|hsl|hwb|lab|lch|oklab|oklch|white|black|navy|red|blue|green|gray|grey|yellow|orange|purple|pink)\b",
            "Use official token variables instead of literal functional or named colours",
            re.I,
        )
    if args.full_page:
        log.require(
            args.target,
            combined,
            bool(re.search(r"Indigenous|First Nations|traditional territor", combined, re.I)),
            "Add and review the required Indigenous acknowledgment footer",
        )


def check_react(args: argparse.Namespace, texts: dict[Path, str], combined: str, log: IssueLog) -> None:
    """Check installed React package use and documented component API patterns."""
    log.require(
        args.target,
        combined,
        "@bcgov/bc-sans/css/BC_Sans.css" in combined,
        "Import BC Sans in the app entry or layout",
    )
    log.require(
        args.target,
        combined,
        "@bcgov/design-system-react-components" in combined,
        "Use @bcgov/design-system-react-components",
    )
    supported = (
        r"@bcgov/design-system-react-components/(?!ssr(?:[\"'])|style\.css(?:[\"'])|css/)"
    )
    for path, text in texts.items():
        log.find(
            path,
            text,
            supported,
            "Import the package root or a documented /ssr, /style.css, /css/* entry; avoid deep imports",
        )
        log.find(path, text, r"<Button\b[^>]*\bonClick\s*=", "Use onPress on Button", re.S)
        log.find(path, text, r"<[\w.-]+\b[^>]*className\s*=\s*[\"']bcds-", "Do not override component internals", re.S)


def check_blazor(args: argparse.Namespace, texts: dict[Path, str], combined: str, log: IssueLog) -> None:
    """Check official token integration and accessible Razor state semantics."""
    log.require(
        args.target,
        combined,
        bool(re.search(r"@bcgov/design-tokens/css/variables\.css|--surface-color-primary-default", combined)),
        "Resolve and copy/import the installed official token CSS for Blazor.",
    )
    for path, text in texts.items():
        if path.suffix != ".razor" and not path.name.endswith(".razor.css"):
            continue
        log.find(path, text, r"#[\da-fA-F]{3,8}\b", "Use official CSS custom properties instead of raw colour")
        if re.search(r"accordion", text, re.I) and "aria-expanded" not in text:
            log.add(path, text, 0, "Accordion needs aria-expanded")
        if "aria-invalid" in text and "aria-describedby" not in text:
            log.add(path, text, 0, "Invalid inputs need aria-describedby")


def check_sharepoint(texts: dict[Path, str], log: IssueLog) -> None:
    """Check SharePoint static and sanitized-fragment boundaries."""
    for path, text in texts.items():
        if re.search(r"<html\b", text, re.I):
            log.require(path, text, "BC Sans" in text, "Static page must load BC Sans")
            log.require(
                path,
                text,
                bool(re.search(r"<head\b[^>]*>[\s\S]*?<style\b", text, re.I)),
                "Static page needs an inline style block in head",
            )
        else:
            log.find(path, text, r"<(?:link|style)\b|var\(\s*--", "Inline fragment cannot use link, style, or CSS variables", re.I)
            log.require(
                path,
                text,
                bool(re.search(r"token source|@bcgov/design-tokens|resolved from", text, re.I)),
                "Record authoritative token provenance or transformation",
            )
        for match in re.finditer(r"<a\b[^>]*href\s*=\s*[\"']([^\"']+)[\"'][^>]*>", text, re.I):
            url = match.group(1)
            external = re.match(r"https?://", url, re.I) or re.search(r"\.(?:pdf|docx|xlsx)(?:[?#]|$)", url, re.I)
            if external and not re.search(r'target\s*=\s*["\']_blank["\']', match.group(), re.I):
                log.add(path, text, match.start(), 'External or download link needs target="_blank"')


def check_pptx(args: argparse.Namespace, texts: dict[Path, str], log: IssueLog) -> None:
    """Check generator discipline and inspect generated deck structure/text."""
    for path, text in texts.items():
        log.find(path, text, r'["\']#[0-9a-fA-F]{3,8}["\']', "PPTX colour must omit #")
        log.find(path, text, r'["\'][0-9a-fA-F]{8}["\']', "Do not encode opacity in hex")
        log.find(path, text, "•", "Use bullet options instead of Unicode bullets")
        if "source_resolver.py" not in text or "tokens-json" not in text:
            log.add(path, text, 0, "PowerPoint generator must resolve @bcgov/design-tokens at runtime")
    decks = collect_pptx_files(args.target)
    for deck in decks:
        try:
            with zipfile.ZipFile(deck) as archive:
                bad_entry = archive.testzip()
                if bad_entry:
                    log.add(deck, "", 0, f"Corrupt ZIP entry: {bad_entry}")
                slides = [name for name in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)]
                if not slides:
                    log.add(deck, "", 0, "No slide XML found in deck")
                for slide in slides:
                    try:
                        xml = ElementTree.fromstring(archive.read(slide))
                    except ElementTree.ParseError as exc:
                        log.add(deck, "", 0, f"Invalid slide XML in {slide}: {exc}")
                        continue
                    text_nodes = xml.findall(".//{http://schemas.openxmlformats.org/drawingml/2006/main}t")
                    if not any(node.text and node.text.strip() for node in text_nodes):
                        log.add(deck, "", 0, f"No slide text found in {slide}", "warning")
                    pictures = xml.findall(".//{http://schemas.openxmlformats.org/presentationml/2006/main}pic")
                    for picture in pictures:
                        description = picture.find(
                            ".//{http://schemas.openxmlformats.org/presentationml/2006/main}cNvPr"
                        )
                        if description is None or not description.attrib.get("descr"):
                            log.add(deck, "", 0, f"Image without alt/description in {slide}", "warning")
                relationships = [
                    name
                    for name in archive.namelist()
                    if name.startswith("ppt/slides/_rels/") and name.endswith(".rels")
                ]
                for relationship in relationships:
                    rel_xml = ElementTree.fromstring(archive.read(relationship))
                    for item in rel_xml:
                        target = item.attrib.get("Target", "")
                        if target.startswith("../media/"):
                            media = str(Path("ppt/slides") / target).replace("\\", "/")
                            parts = media.split("/")
                            normalized: list[str] = []
                            for part in parts:
                                if part == "..":
                                    normalized.pop()
                                elif part != ".":
                                    normalized.append(part)
                            resolved_media = "/".join(normalized)
                            if resolved_media not in archive.namelist():
                                log.add(deck, "", 0, f"Missing slide image target {target}")
                            elif target.lower().endswith(".png"):
                                if not archive.read(resolved_media).startswith(b"\x89PNG\r\n\x1a\n"):
                                    log.add(deck, "", 0, f"Invalid PNG image target {target}")
        except (OSError, zipfile.BadZipFile) as exc:
            log.add(deck, "", 0, f"Cannot read PowerPoint file: {exc}")
            continue
        result = subprocess.run([sys.executable, "-m", "markitdown", str(deck)], capture_output=True, text=True)
        if result.returncode:
            log.add(deck, "", 0, "markitdown unavailable or failed; inspect slides manually", "warning")
        else:
            log.require(deck, result.stdout, bool(result.stdout.strip()), "No slide text extracted")
            log.find(
                deck,
                result.stdout,
                r"\b(?:lorem|ipsum|xxxx|presentation title|subtitle or department name)\b",
                "Placeholder or fictional-example text found",
                re.I,
            )


def check_oracle_forms(args: argparse.Namespace, combined: str, log: IssueLog) -> None:
    """Check Oracle output is generated rather than maintained as token literals."""
    log.require(
        args.target,
        combined,
        "generate_oracle_forms_theme.py" in combined or "ObjectLibrary" in combined,
        "Generate or inspect Oracle Forms objects from resolved upstream tokens",
    )
    if "colors_and_type.css" in combined:
        log.add(
            args.target,
            combined,
            combined.find("colors_and_type.css"),
            "Use resolved official tokens; colors_and_type.css is no longer authoritative",
        )


def parse_arguments() -> argparse.Namespace:
    """Parse verifier command-line options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=MODES)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--official-root", type=Path)
    parser.add_argument("--tokens-css", type=Path, help="Explicit authoritative token CSS for offline checks.")
    parser.add_argument("--full-page", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not args.target.exists():
        parser.error(f"target does not exist: {args.target}")
    return args


def main() -> int:
    """Resolve evidence, run the selected mode check, and print findings."""
    args = parse_arguments()
    log = IssueLog()
    try:
        _tokens, provenance = resolve_evidence(args)
    except ResolutionError as exc:
        print(f"authoritative source unavailable: {exc}", file=sys.stderr)
        return 2
    texts = collect_text_files(args.target, log)
    combined = "\n".join(texts.values())
    check_common(texts, log)
    checks: dict[str, Callable[[], None]] = {
        "core": lambda: check_core(args, texts, combined, log),
        "react": lambda: check_react(args, texts, combined, log),
        "blazor": lambda: check_blazor(args, texts, combined, log),
        "sharepoint": lambda: check_sharepoint(texts, log),
        "pptx": lambda: check_pptx(args, texts, log),
        "oracle-forms": lambda: check_oracle_forms(args, combined, log),
    }
    checks[args.mode]()
    payload = {
        "issues": log.issues,
        "passed": not log.has_errors(),
        "tokenSource": provenance,
        "standard": "Official B.C. Design System plus WCAG 2.2 AA review",
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        for item in log.issues:
            print(f"{item['file']}:{item['line']}: {item['severity']}: {item['message']}")
        if not log.issues:
            print("Static checks passed; complete the mode acceptance and human accessibility review.")
    return 1 if log.has_errors() else 0


if __name__ == "__main__":
    sys.exit(main())
