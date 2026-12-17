#!/usr/bin/env python3
"""
Purpose: generate optional legacy aliases backed by official token variables.
Inputs: resolved @bcgov/design-tokens CSS or `--css`, plus a consumer/project
root. Dependencies: Python stdlib and `source_resolver.py`.
Usage: python generate_compatibility_tokens.py --out <file> --project-root <root>
Index: generate, main. Public constants: ALIASES. Output contains var()
references only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from source_resolver import ResolutionError, SourceResolver, load_css_tokens


ALIASES = {
    "font-primary": "typography-font-families-bc-sans",
    "font-secondary": "typography-font-families-bc-sans",
    "fw-regular": "typography-font-weights-regular",
    "fw-bold": "typography-font-weights-bold",
    "text-label-sm": "typography-font-size-label",
    "text-body-sm": "typography-font-size-small-body",
    "text-body": "typography-font-size-body",
    "text-body-lg": "typography-font-size-large-body",
    "text-h5": "typography-font-size-h5",
    "text-h4": "typography-font-size-h4",
    "text-h3": "typography-font-size-h3",
    "text-h2": "typography-font-size-h2",
    "text-h1": "typography-font-size-h1",
    "text-display": "typography-font-size-display",
    "lh-label": "typography-line-heights-xxxdense",
    "lh-body-sm": "typography-line-heights-xxdense",
    "lh-body": "typography-line-heights-xdense",
    "lh-body-lg": "typography-line-heights-dense",
    "lh-h5": "typography-line-heights-regular",
    "lh-h4": "typography-line-heights-sparse",
    "lh-h3": "typography-line-heights-xsparse",
    "lh-h2": "typography-line-heights-xxsparse",
    "lh-h1": "typography-line-heights-xxsparse",
    "color-brand-primary": "surface-color-primary-default",
    "color-brand-primary-hover": "surface-color-primary-hover",
    "color-brand-primary-pressed": "surface-color-primary-pressed",
    "color-brand-focus": "surface-color-border-active",
    "color-brand-link": "typography-color-link",
    "color-text-primary": "typography-color-primary",
    "color-text-secondary": "typography-color-secondary",
    "color-text-placeholder": "typography-color-placeholder",
    "color-text-disabled": "typography-color-disabled",
    "color-text-link": "typography-color-link",
    "color-text-danger": "typography-color-danger",
    "color-text-invert": "typography-color-primary-invert",
    "color-text-invert-secondary": "typography-color-secondary-invert",
    "color-surface-white": "surface-color-background-white",
    "color-surface-default": "surface-color-background-light-gray",
    "color-surface-hover": "surface-color-secondary-hover",
    "color-surface-pressed": "surface-color-secondary-pressed",
    "color-surface-disabled": "surface-color-secondary-disabled",
    "color-surface-dark": "theme-gray-110",
    "color-border": "surface-color-border-default",
    "color-border-dark": "surface-color-border-dark",
    "color-border-indigenous": "theme-gold-60",
    "color-danger": "support-border-color-danger",
    "color-danger-hover": "surface-color-primary-danger-button-hover",
    "color-danger-bg": "support-surface-color-danger",
    "color-danger-border": "support-border-color-danger",
    "color-success": "support-border-color-success",
    "color-success-bg": "support-surface-color-success",
    "color-success-border": "support-border-color-success",
    "color-warning": "support-border-color-warning",
    "color-warning-bg": "support-surface-color-warning",
    "color-warning-border": "support-border-color-warning",
    "color-info": "support-border-color-info",
    "color-info-bg": "support-surface-color-info",
    "color-info-border": "support-border-color-info",
    "space-1": "layout-padding-xsmall",
    "space-2": "layout-padding-small",
    "space-3": "layout-padding-medium",
    "space-4": "layout-padding-large",
    "space-5": "layout-padding-xlarge",
    "radius-sm": "layout-border-radius-medium",
    "radius-md": "layout-border-radius-large",
    "shadow-default": "surface-shadow-none",
    "shadow-sm": "surface-shadow-small",
    "shadow-md": "surface-shadow-medium",
    "shadow-lg": "surface-shadow-large",
}


def generate(tokens: dict[str, str], provenance: str) -> str:
    """Build generated CSS aliases after checking every source token exists."""
    missing = sorted(source for source in ALIASES.values() if source not in tokens)
    if missing:
        raise ResolutionError(f"Cannot generate compatibility aliases; missing official tokens: {', '.join(missing)}")
    lines = [
        "/* Generated compatibility aliases. Do not edit or treat as a new token source. */",
        f"/* Source: {provenance} */",
        "",
        ":root {",
    ]
    lines.extend(
        f"  --{legacy}: var(--{source});"
        for legacy, source in sorted(ALIASES.items())
    )
    lines.append("}")
    return "\n".join(lines) + "\n"


def main(argv: Optional[list[str]] = None) -> int:
    """Resolve source tokens and write the compatibility stylesheet."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--official-root", type=Path)
    parser.add_argument("--css", type=Path, help="Explicit authoritative token CSS.")
    args = parser.parse_args(argv)
    try:
        if args.css:
            path = args.css.resolve()
            provenance = f"explicit source: {path}"
        else:
            resource = SourceResolver(args.project_root, args.official_root).resolve("design-tokens-css")
            path = Path(resource.path)
            provenance = f"{resource.environment}: {path}"
            if resource.description:
                provenance += f" ({resource.description})"
        content = generate(load_css_tokens(path), provenance)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(content, encoding="utf-8")
        print(f"Wrote generated compatibility aliases to {args.out}")
        return 0
    except (OSError, ResolutionError) as exc:
        print(f"Cannot generate compatibility aliases: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
