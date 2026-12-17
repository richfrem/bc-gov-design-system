#!/usr/bin/env python3
"""
Purpose: generate Oracle Forms XML, PL/SQL, and a contrast map from official
@bcgov/design-tokens CSS. Inputs: `--project-root` or explicit `--css`, output
directory, prefix, palette mode, and optional body size. Dependencies: Python
stdlib plus `source_resolver.py`; Oracle compilation happens outside this tool.
Usage: python generate_oracle_forms_theme.py --project-root <root> --out <dir>
Index: resolve_token_source, normalize_legacy_names, validate_generated_text, hex_rgb, _lab, palette,
nearest_palette, _luminance, contrast, nearest_palette_with_contrast,
length_px, forms_size, _attr, build_olb, build_pld, build_mapping, main.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from typing import Optional

from source_resolver import ResolutionError, SourceResolver, load_css_tokens


STEPS_RG = (0, 25, 50, 75, 88, 100)
STEPS_B = (0, 50, 75, 88, 100)
NAMED = {"black": "#000000", "white": "#FFFFFF"}

# This is adapter-specific semantic mapping. Values are always read from upstream.
ROLES = {
    "TEXT": ("surface-color-secondary-default", "typography-color-primary", "typography-font-size-body", False),
    "TEXT_SECONDARY": ("surface-color-background-white", "typography-color-secondary", "typography-font-size-small-body", False),
    "DISPLAY": ("surface-color-background-light-gray", "typography-color-primary", "typography-font-size-body", False),
    "DISABLED": ("surface-color-forms-disabled", "typography-color-disabled", "typography-font-size-body", False),
    "CANVAS": ("surface-color-background-light-gray", "typography-color-primary", "typography-font-size-body", False),
    "PROMPT": ("surface-color-background-light-gray", "typography-color-primary", "typography-font-size-small-body", True),
    "BUTTON_PRIMARY": ("surface-color-primary-button-default", "typography-color-primary-invert", "typography-font-size-body", True),
    "BUTTON_SECONDARY": ("surface-color-secondary-button-default", "surface-color-primary-default", "typography-font-size-body", True),
    "BUTTON_DANGER": ("surface-color-primary-danger-button-default", "typography-color-primary-invert", "typography-font-size-body", True),
    "CURRENT_RECORD": ("support-surface-color-info", "typography-color-primary", "typography-font-size-body", False),
    "CURRENT_ITEM": ("support-surface-color-info", "surface-color-border-active", "typography-font-size-body", True),
    "INFO": ("support-surface-color-info", "support-border-color-info", "typography-font-size-body", False),
    "SUCCESS": ("support-surface-color-success", "support-border-color-success", "typography-font-size-body", False),
    "WARNING": ("support-surface-color-warning", "typography-color-primary", "typography-font-size-body", False),
    "DANGER": ("support-surface-color-danger", "typography-color-danger", "typography-font-size-body", False),
    "HEADER": ("surface-color-primary-default", "typography-color-primary-invert", "typography-font-size-h4", True),
    "TITLE": ("surface-color-background-light-gray", "surface-color-primary-default", "typography-font-size-h3", True),
    "FOOTER": ("theme-gray-110", "typography-color-primary-invert", "typography-font-size-small-body", False),
}

# Names only; values are never retained. This lets explicit legacy CSS files migrate.
LEGACY_TOKEN_NAMES = {
    "surface-white": "surface-color-background-white",
    "surface-default": "surface-color-background-light-gray",
    "surface-disabled": "surface-color-forms-disabled",
    "surface-dark": "theme-gray-110",
    "text-primary": "typography-color-primary",
    "text-secondary": "typography-color-secondary",
    "text-disabled": "typography-color-disabled",
    "text-danger": "typography-color-danger",
    "text-invert": "typography-color-primary-invert",
    "brand-primary": "surface-color-primary-default",
    "danger": "surface-color-primary-danger-button-default",
    "info-bg": "support-surface-color-info",
    "success-bg": "support-surface-color-success",
    "warning-bg": "support-surface-color-warning",
    "danger-bg": "support-surface-color-danger",
    "text-body": "typography-font-size-body",
    "text-body-sm": "typography-font-size-small-body",
    "text-h4": "typography-font-size-h4",
    "text-h3": "typography-font-size-h3",
}


def resolve_token_source(
    project_root: Path,
    official_root: Optional[Path],
    explicit_css: Optional[Path],
) -> tuple[dict[str, str], str]:
    if explicit_css:
        path = explicit_css.resolve()
        return normalize_legacy_names(load_css_tokens(path)), f"explicit source: {path}"
    resource = SourceResolver(project_root, official_root, strict_generation=True).resolve("design-tokens-css")
    provenance = f"{resource.environment}: {resource.path}"
    if resource.description:
        provenance += f" ({resource.description})"
    return normalize_legacy_names(load_css_tokens(Path(resource.path))), provenance


def normalize_legacy_names(tokens: dict[str, str]) -> dict[str, str]:
    normalized = dict(tokens)
    for legacy, official in LEGACY_TOKEN_NAMES.items():
        if legacy in normalized and official not in normalized:
            normalized[official] = normalized[legacy]
    return normalized


def validate_generated_text(prefix: str, xml_text: str, pld_text: str) -> None:
    """Validate generated XML structure and reject known-invalid PL/SQL expressions."""
    try:
        root = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError as exc:
        raise ResolutionError(f"Generated object-library XML is invalid: {exc}") from exc
    names = {element.attrib.get("Name") for element in root.iter() if element.attrib.get("Name")}
    expected_roles = {f"{prefix}_VA_{role}" for role in ROLES}
    missing_roles = sorted(expected_roles - names)
    if missing_roles:
        raise ResolutionError(f"Generated object library is missing roles: {', '.join(missing_roles)}")
    if re.search(r"CASE\s+WHEN\s+v_bold", pld_text, re.I):
        raise ResolutionError("Generated PL/SQL uses a BOOLEAN SQL CASE expression")
    if "IF v_bold THEN" not in pld_text or "END IF;" not in pld_text:
        raise ResolutionError("Generated PL/SQL lacks the explicit BOOLEAN font-weight branch")


def hex_rgb(value: str) -> tuple[int, int, int]:
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(f"Expected six-digit hex colour, got {value!r}")
    raw = value.lstrip("#")
    return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)


def _lab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    def linear(channel: float) -> float:
        channel /= 255
        return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(channel) for channel in rgb)
    x = (0.4124 * red + 0.3576 * green + 0.1805 * blue) / 0.95047
    y = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    z = (0.0193 * red + 0.1192 * green + 0.9505 * blue) / 1.08883

    def curve(value: float) -> float:
        return value ** (1 / 3) if value > 0.008856 else 7.787 * value + 16 / 116

    fx, fy, fz = curve(x), curve(y), curve(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def palette() -> dict[str, str]:
    entries = dict(NAMED)
    for number in range(4, 100, 4):
        channel = round(255 * (100 - number) / 100)
        entries[f"gray{number}"] = f"#{channel:02X}{channel:02X}{channel:02X}"
    for red in STEPS_RG:
        for green in STEPS_RG:
            for blue in STEPS_B:
                rgb = tuple(round(value * 255 / 100) for value in (red, green, blue))
                entries[f"r{red}g{green}b{blue}"] = "#%02X%02X%02X" % rgb
    return entries


PALETTE = palette()


def nearest_palette(hex_colour: str) -> tuple[str, float]:
    target = _lab(hex_rgb(hex_colour))
    return min(
        ((name, math.dist(target, _lab(hex_rgb(value)))) for name, value in PALETTE.items()),
        key=lambda item: item[1],
    )


def _luminance(value: str) -> float:
    def linear(channel: int) -> float:
        channel /= 255
        return channel / 12.92 if channel <= 0.03928 else ((channel + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(channel) for channel in hex_rgb(value))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def nearest_palette_with_contrast(colour: str, backgrounds: list[str], minimum: float = 4.5) -> tuple[str, float]:
    target = _lab(hex_rgb(colour))
    candidates = [
        (name, value)
        for name, value in PALETTE.items()
        if all(contrast(value, background) >= minimum for background in backgrounds)
    ]
    if not candidates:
        return nearest_palette(colour)
    return min(
        ((name, math.dist(target, _lab(hex_rgb(value)))) for name, value in candidates),
        key=lambda item: item[1],
    )


def length_px(value: str, root_px: float = 16.0) -> float:
    value = value.strip().lower()
    if value.endswith("rem"):
        return float(value[:-3]) * root_px
    if value.endswith("px"):
        return float(value[:-2])
    raise ValueError(f"Unsupported token length {value!r}; expected px or rem.")


def forms_size(value: str, scale: float = 1.0, root_px: float = 16.0) -> int:
    return max(8, round(length_px(value, root_px) * 0.75 * scale)) * 100


def _attr(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;").replace("\n", "&#10;")


def build_olb(prefix: str, tokens: dict[str, str], colours: dict[str, str], scale: float) -> str:
    attributes = []
    for role, (background, foreground, size, bold) in ROLES.items():
        attributes.append(
            f'      <VisualAttribute Name="{prefix}_VA_{role}" VisualAttributeType="Common" '
            f'BackColor="{colours[background]}" ForegroundColor="{colours[foreground]}" FontName="BC Sans" '
            f'FontSize="{forms_size(tokens[size], scale)}" FontWeight="{"Bold" if bold else "Medium"}" '
            f'FontStyle="Plain" FontSpacing="Normal" '
            f'Comment="{_attr(f"bg {background} {tokens[background]}, fg {foreground} {tokens[foreground]}")}"/>'
        )
    body = forms_size(tokens["typography-font-size-body"], scale)
    small = forms_size(tokens["typography-font-size-small-body"], scale)
    font = f'FontName="BC Sans" FontSize="{body}" FontStyle="Plain" FontSpacing="Normal"'
    prompt = (
        f'PromptForegroundColor="{colours["typography-color-primary"]}" PromptFontName="BC Sans" '
        f'PromptFontSize="{small}" PromptFontWeight="Bold"'
    )
    classes = {
        "TEXT_ITEM": f'{font} FontWeight="Medium" BackColor="{colours["surface-color-background-white"]}" ForegroundColor="{colours["typography-color-primary"]}" Height="28" Bevel="Lowered" {prompt}',
        "DISPLAY_ITEM": f'{font} FontWeight="Medium" BackColor="{colours["surface-color-background-light-gray"]}" ForegroundColor="{colours["typography-color-primary"]}" Height="28" Bevel="None" {prompt}',
        "BUTTON_PRIMARY": f'{font} FontWeight="Bold" BackColor="{colours["surface-color-primary-button-default"]}" ForegroundColor="{colours["typography-color-primary-invert"]}" Height="32"',
        "BUTTON_SECONDARY": f'{font} FontWeight="Bold" BackColor="{colours["surface-color-secondary-button-default"]}" ForegroundColor="{colours["surface-color-primary-default"]}" Height="32"',
        "BUTTON_DANGER": f'{font} FontWeight="Bold" BackColor="{colours["surface-color-primary-danger-button-default"]}" ForegroundColor="{colours["typography-color-primary-invert"]}" Height="32"',
        "CANVAS": f'BackColor="{colours["surface-color-background-light-gray"]}"',
        "TAB_CANVAS": f'BackColor="{colours["surface-color-background-light-gray"]}" FontName="BC Sans" FontSize="{body}"',
    }
    for name, properties in classes.items():
        attributes.append(f'      <PropertyClass Name="{prefix}_PC_{name}" {properties}/>')
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Module version="141020000" xmlns="http://xmlns.oracle.com/Forms">\n'
        f'  <ObjectLibrary Name="{prefix}_THEME">\n'
        f'    <ObjectLibraryTab Name="{prefix}_STANDARD" Label="BC Design System tokens applied">\n'
        + "\n".join(attributes)
        + "\n    </ObjectLibraryTab>\n  </ObjectLibrary>\n</Module>\n"
    )


def build_pld(
    prefix: str,
    tokens: dict[str, str],
    colours: dict[str, str],
    mode: str,
    scale: float,
    provenance: str,
) -> str:
    package = prefix.lower()
    colour_names = sorted(name for name, value in tokens.items() if value.startswith("#"))
    constants = "\n".join(
        f"  c_{name.replace('-', '_')} CONSTANT VARCHAR2(7) := '{tokens[name].upper()}';  -- palette {colours[name]}"
        for name in colour_names
    )
    palette_cases = "\n".join(
        f"      WHEN '{tokens[name].upper()}' THEN RETURN '{colours[name]}';" for name in colour_names
    )
    roles = "\n".join(
        f"      WHEN '{role}' THEN p_bg := c_{background.replace('-', '_')}; p_fg := c_{foreground.replace('-', '_')}; "
        f"p_size := {forms_size(tokens[size], scale)}; p_bold := {'TRUE' if bold else 'FALSE'};"
        for role, (background, foreground, size, bold) in ROLES.items()
    )
    default_background = "surface-color-background-white"
    default_foreground = "typography-color-primary"
    return f"""PACKAGE {package}_theme IS
  -- Generated from authoritative @bcgov/design-tokens values by generate_oracle_forms_theme.py.
  -- Source: {provenance}
  -- Do not edit by hand; regenerate when the installed token version changes.
{constants}
  c_font CONSTANT VARCHAR2(30) := 'BC Sans';
  g_colour_mode VARCHAR2(10) := '{mode.upper()}';
  FUNCTION colour_spec(p_hex IN VARCHAR2) RETURN VARCHAR2;
  PROCEDURE role_style(p_role IN VARCHAR2, p_bg OUT VARCHAR2, p_fg OUT VARCHAR2, p_size OUT NUMBER, p_bold OUT BOOLEAN);
  PROCEDURE apply_item(p_item IN VARCHAR2, p_role IN VARCHAR2);
  PROCEDURE apply_canvas(p_canvas IN VARCHAR2, p_role IN VARCHAR2 DEFAULT 'CANVAS');
  PROCEDURE mark_current_item;
  PROCEDURE unmark_item(p_item IN VARCHAR2, p_role IN VARCHAR2 DEFAULT 'TEXT');
END;

PACKAGE BODY {package}_theme IS
  FUNCTION palette_name(p_hex IN VARCHAR2) RETURN VARCHAR2 IS
  BEGIN
    CASE UPPER(p_hex)
{palette_cases}
      ELSE RETURN 'black';
    END CASE;
  END;

  FUNCTION colour_spec(p_hex IN VARCHAR2) RETURN VARCHAR2 IS
    r NUMBER := TO_NUMBER(SUBSTR(p_hex, 2, 2), 'XX');
    g NUMBER := TO_NUMBER(SUBSTR(p_hex, 4, 2), 'XX');
    b NUMBER := TO_NUMBER(SUBSTR(p_hex, 6, 2), 'XX');
  BEGIN
    IF g_colour_mode = 'RGB255' THEN RETURN 'r' || r || 'g' || g || 'b' || b; END IF;
    RETURN palette_name(p_hex);
  END;

  PROCEDURE role_style(p_role IN VARCHAR2, p_bg OUT VARCHAR2, p_fg OUT VARCHAR2, p_size OUT NUMBER, p_bold OUT BOOLEAN) IS
  BEGIN
    CASE UPPER(p_role)
{roles}
      ELSE
        p_bg := c_{default_background.replace('-', '_')};
        p_fg := c_{default_foreground.replace('-', '_')};
        p_size := {forms_size(tokens["typography-font-size-body"], scale)};
        p_bold := FALSE;
    END CASE;
  END;

  PROCEDURE apply_item(p_item IN VARCHAR2, p_role IN VARCHAR2) IS
    v_bg VARCHAR2(7); v_fg VARCHAR2(7); v_size NUMBER; v_bold BOOLEAN;
  BEGIN
    role_style(p_role, v_bg, v_fg, v_size, v_bold);
    SET_ITEM_PROPERTY(p_item, BACKGROUND_COLOR, colour_spec(v_bg));
    SET_ITEM_PROPERTY(p_item, FOREGROUND_COLOR, colour_spec(v_fg));
    SET_ITEM_PROPERTY(p_item, FONT_NAME, c_font);
    SET_ITEM_PROPERTY(p_item, FONT_SIZE, v_size);
    IF v_bold THEN
      SET_ITEM_PROPERTY(p_item, FONT_WEIGHT, FONT_BOLD);
    ELSE
      SET_ITEM_PROPERTY(p_item, FONT_WEIGHT, FONT_MEDIUM);
    END IF;
  END;

  PROCEDURE apply_canvas(p_canvas IN VARCHAR2, p_role IN VARCHAR2 DEFAULT 'CANVAS') IS
    v_bg VARCHAR2(7); v_fg VARCHAR2(7); v_size NUMBER; v_bold BOOLEAN;
  BEGIN
    role_style(p_role, v_bg, v_fg, v_size, v_bold);
    SET_CANVAS_PROPERTY(p_canvas, BACKGROUND_COLOR, colour_spec(v_bg));
  END;

  PROCEDURE mark_current_item IS
    v_item VARCHAR2(200) := NAME_IN('SYSTEM.CURSOR_ITEM');
  BEGIN
    IF GET_ITEM_PROPERTY(v_item, ITEM_TYPE) IN ('TEXT ITEM', 'LIST') THEN apply_item(v_item, 'CURRENT_ITEM'); END IF;
  END;

  PROCEDURE unmark_item(p_item IN VARCHAR2, p_role IN VARCHAR2 DEFAULT 'TEXT') IS
  BEGIN
    apply_item(p_item, p_role);
  END;
END;
"""


def build_mapping(
    prefix: str,
    tokens: dict[str, str],
    colours: dict[str, str],
    distances: dict[str, float],
    provenance: str,
) -> str:
    rows = ["| Token | Exact | Forms palette | Delta E |", "|---|---|---|---:|"]
    for name in sorted(tokens):
        if name in colours:
            rows.append(
                f"| `{name}` | `{tokens[name]}` | `{colours[name]}` (`{PALETTE[colours[name]]}`) | {distances[name]:.1f} |"
            )
    pairs = ["| Role | Contrast exact | Contrast palette | AA (4.5:1) |", "|---|---:|---:|---|"]
    for role, (background, foreground, _size, _bold) in ROLES.items():
        exact = contrast(tokens[background], tokens[foreground])
        mapped = contrast(PALETTE[colours[background]], PALETTE[colours[foreground]])
        pairs.append(f"| `{role}` | {exact:.2f} | {mapped:.2f} | {'pass' if mapped >= 4.5 else '**fail**'} |")
    return (
        f"# {prefix} Oracle Forms token mapping\n\n"
        f"Source: `{provenance}`\n\n"
        "Generated output only. The official package remains the source of truth.\n\n"
        + "\n".join(rows)
        + "\n\n## Role contrast after palette mapping\n\n"
        + "\n".join(pairs)
        + "\n"
    )


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--prefix", default="BCDS")
    parser.add_argument("--css", type=Path, help="Explicit authoritative or legacy token CSS path.")
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--official-root", type=Path)
    parser.add_argument("--runtime-colours", choices=["rgb255", "palette"], default="rgb255")
    parser.add_argument("--base-size", type=float, help="Body text size in points; other roles scale from it.")
    args = parser.parse_args(argv)

    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,9}", args.prefix):
        print("--prefix: 1-10 letters, digits or underscores, starting with a letter", file=sys.stderr)
        return 2
    try:
        tokens, provenance = resolve_token_source(args.project_root, args.official_root, args.css)
        required = {token for role in ROLES.values() for token in role[:3]}
        missing = sorted(required - tokens.keys())
        if missing:
            raise ResolutionError(f"Token source {provenance} is missing required tokens: {', '.join(missing)}")
        scale = 1.0
        if args.base_size is not None:
            if not 8 <= args.base_size <= 16:
                print("--base-size must be from 8 to 16 points", file=sys.stderr)
                return 2
            scale = args.base_size / (length_px(tokens["typography-font-size-body"]) * 0.75)

        colours, distances = {}, {}
        for name, value in tokens.items():
            if value.startswith("#"):
                colours[name], distances[name] = nearest_palette(value)

        for foreground in sorted({role[1] for role in ROLES.values()}):
            backgrounds = [
                background
                for background, candidate, _size, _bold in ROLES.values()
                if candidate == foreground and contrast(tokens[background], tokens[foreground]) >= 4.5
            ]
            if any(
                contrast(PALETTE[colours[foreground]], PALETTE[colours[background]]) < 4.5
                for background in backgrounds
            ):
                colours[foreground], distances[foreground] = nearest_palette_with_contrast(
                    tokens[foreground],
                    [PALETTE[colours[background]] for background in backgrounds],
                )
    except (ResolutionError, OSError, ValueError) as exc:
        print(f"Cannot generate Oracle Forms theme: {exc}", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    prefix = args.prefix.upper()
    stem = prefix.lower() + "_theme"
    files = {
        f"{stem}_olb.xml": build_olb(prefix, tokens, colours, scale),
        f"{stem}.pld": build_pld(prefix, tokens, colours, args.runtime_colours, scale, provenance),
        f"{stem}_mapping.md": build_mapping(prefix, tokens, colours, distances, provenance),
    }
    validate_generated_text(prefix, files[f"{stem}_olb.xml"], files[f"{stem}.pld"])
    for filename, content in files.items():
        path = args.out / filename
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
