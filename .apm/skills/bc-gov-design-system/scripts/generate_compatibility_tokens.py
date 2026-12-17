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
import re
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
    "lh-h2": "typography-line-heights-xsparse",
    "lh-h1": "typography-line-heights-xxsparse",
    "lh-h6": "typography-line-heights-dense",
    "lh-heading": None,
    "lh-display": "typography-line-heights-auto",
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
    "color-info": "surface-color-border-active",
    "color-info-bg": "theme-blue-20",
    "color-info-border": "surface-color-border-active",
    "space-1": "layout-padding-xsmall",
    "space-2": "layout-padding-small",
    "space-3": "calc(var(--layout-padding-xsmall) + var(--layout-padding-small))",
    "space-4": "layout-padding-medium",
    "space-5": "layout-padding-large",
    "space-6": "layout-padding-xlarge",
    "space-7": "layout-margin-xxxlarge",
    "space-8": "calc(2 * var(--layout-padding-xlarge))",
    "space-9": "calc(var(--layout-margin-huge) + var(--layout-margin-xlarge))",
    "space-10": "calc(2 * var(--layout-margin-xxxlarge))",
    "radius-sm": "layout-border-radius-medium",
    "radius-md": "calc(2 * var(--layout-border-radius-medium))",
    "radius-lg": "calc(4 * var(--layout-border-radius-large))",
    "radius-full": "layout-border-radius-circular",
    "shadow-default": "surface-shadow-none",
    "shadow-sm": "surface-shadow-small",
    "shadow-md": "surface-shadow-medium",
    "shadow-lg": "surface-shadow-large",
    "focus-ring": "0 0 0 2px var(--theme-gray-white), 0 0 0 4px var(--surface-color-border-active)",
    "focus-ring-offset": "2px",
}

NOTES = {
    "lh-heading": "Unsupported page-layout rule: 1.5 remains host CSS, not a token.",
    "radius-full": "Equivalent pill semantics; official circular token is 9999px rather than legacy 999px.",
    "space-8": "Derived from two official 2rem padding steps.",
    "space-9": "Derived from official 3.5rem and 2rem margins (56px + 32px).",
    "space-10": "Derived from two official 3rem margins.",
}


def generate(tokens: dict[str, str], provenance: str) -> str:
    """Build generated CSS aliases after checking every source token exists."""
    referenced = {
        source
        for expression in ALIASES.values()
        if expression
        for source in re.findall(r"--([a-zA-Z0-9-]+)", expression)
    } | {
        expression
        for expression in ALIASES.values()
        if expression and "var(" not in expression and "calc(" not in expression and not expression.endswith("px")
    }
    missing = sorted(source for source in referenced if source not in tokens)
    if missing:
        raise ResolutionError(f"Cannot generate compatibility aliases; missing official tokens: {', '.join(missing)}")
    lines = [
        "/* Generated compatibility aliases. Do not edit or treat as a new token source. */",
        f"/* Source: {provenance} */",
        "",
        ":root {",
    ]
    for legacy, expression in sorted(ALIASES.items()):
        if expression is None:
            lines.append(f"  /* {legacy}: unsupported. {NOTES[legacy]} */")
            continue
        value = (
            f"var(--{expression})"
            if "var(" not in expression and "calc(" not in expression and not expression.endswith("px")
            else expression
        )
        lines.append(f"  --{legacy}: {value};")
        if legacy in NOTES:
            lines.append(f"  /* compatibility note: {NOTES[legacy]} */")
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
            resource = SourceResolver(
                args.project_root,
                args.official_root,
                strict_generation=True,
            ).resolve("design-tokens-css")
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
