#!/usr/bin/env python3
"""
generate_oracle_forms_theme.py (CLI)
=====================================

Purpose:
    Generate the B.C. Design System theme for Oracle Forms from assets/colors_and_type.css, so the
    Forms theme stays in step with the web tokens:
      1. <prefix>_theme_olb.xml  Object library (Forms 14c XML): one visual attribute per role and
                                 property classes for text items, display items, buttons, canvases
                                 and windows. Colours are the nearest Forms palette entries.
      2. <prefix>_theme.pld      PL/SQL library source: package <PREFIX>_THEME with every colour
                                 token (exact hex and palette name) and apply_* helpers that set
                                 colours and fonts at run time.
      3. <prefix>_theme_mapping.md  Each token, its palette match, the colour distance (CIE76
                                 delta E) and WCAG contrast of each pair before and after mapping.

    Why the palette: the Forms Standalone Launcher draws only colours in the Forms palette
    (default.pal: rRgGbB with R and G in 0/25/50/75/88/100 and B in 0/50/75/88/100, plus named
    colours); hex values compile but draw black. See references/modes/oracle-forms.md.

Usage Examples:
    python3 scripts/generate_oracle_forms_theme.py --out /tmp/bcds-forms
    python3 scripts/generate_oracle_forms_theme.py --out build/theme --prefix BCDS --runtime-colours palette

CLI Arguments:
    --out DIR                Output folder (created)
    --prefix NAME            Object name prefix (default BCDS; letters, digits, underscore)
    --css FILE               Token file (default: assets/colors_and_type.css)
    --runtime-colours MODE   Colour format the PL/SQL helpers use at run time:
                             rgb255 (default: exact colours, 'r1g51b102', verified in FSAL) | palette

Output / exit codes:
    The three files. 0 = written, 1 = a token is missing, 2 = usage.

Key Functions:
    - parse_tokens(css: str) -> Dict[str, str]
    - nearest_palette(hex_colour: str) -> Tuple[str, float]
    - contrast(a: str, b: str) -> float
    - build_olb(...), build_pld(...), build_mapping(...)
"""

import argparse
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ASSETS = Path(__file__).resolve().parent.parent / "assets"
STEPS_RG = (0, 25, 50, 75, 88, 100)
STEPS_B = (0, 50, 75, 88, 100)
NAMED = {"black": "#000000", "white": "#FFFFFF"}

# Role -> (background token, foreground token, font size px token, bold)
ROLES: Dict[str, Tuple[str, str, str, bool]] = {
    "TEXT": ("surface-white", "text-primary", "text-body", False),
    "TEXT_SECONDARY": ("surface-white", "text-secondary", "text-body-sm", False),
    "DISPLAY": ("surface-default", "text-primary", "text-body", False),
    "DISABLED": ("surface-disabled", "text-secondary", "text-body", False),
    "CANVAS": ("surface-default", "text-primary", "text-body", False),
    "PROMPT": ("surface-default", "text-primary", "text-body-sm", True),
    "BUTTON_PRIMARY": ("brand-primary", "text-invert", "text-body", True),
    "BUTTON_SECONDARY": ("surface-white", "brand-primary", "text-body", True),
    "BUTTON_DANGER": ("danger", "text-invert", "text-body", True),
    "CURRENT_RECORD": ("info-bg", "text-primary", "text-body", False),
    "CURRENT_ITEM": ("info-bg", "brand-primary", "text-body", True),
    "INFO": ("info-bg", "text-primary", "text-body", False),
    "SUCCESS": ("success-bg", "text-primary", "text-body", False),
    "WARNING": ("warning-bg", "text-primary", "text-body", False),
    "DANGER": ("danger-bg", "text-danger", "text-body", False),
    "HEADER": ("brand-primary", "text-invert", "text-h4", True),
    "TITLE": ("surface-default", "brand-primary", "text-h3", True),
    "FOOTER": ("surface-dark", "text-invert", "text-body-sm", False),
}


def parse_tokens(css: str) -> Dict[str, str]:
    """Return {token-name-without-prefix: value} for --color-* and --text-* custom properties."""
    tokens = {}
    for _kind, name, value in re.findall(r"--(color|text)-([a-z0-9-]+):\s*([^;]+);", css):
        tokens[name if _kind == "color" else f"text-{name}"] = value.strip()
    return tokens


def hex_rgb(h: str) -> Tuple[int, int, int]:
    """'#013366' -> (1, 51, 102)."""
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lab(rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
    """sRGB (0-255) to CIE L*a*b* (D65)."""
    def lin(c: float) -> float:
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116  # noqa: E731
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def palette() -> Dict[str, str]:
    """Forms default palette colour names -> hex. grayN runs light to dark: gray4 is 96% white (verified in FSAL)."""
    entries = dict(NAMED)
    for n in range(4, 100, 4):
        v = round(255 * (100 - n) / 100)
        entries[f"gray{n}"] = "#%02X%02X%02X" % (v, v, v)
    for r in STEPS_RG:
        for g in STEPS_RG:
            for b in STEPS_B:
                rgb = tuple(round(v * 255 / 100) for v in (r, g, b))
                entries[f"r{r}g{g}b{b}"] = "#%02X%02X%02X" % rgb
    return entries


PALETTE = palette()


def nearest_palette(hex_colour: str) -> Tuple[str, float]:
    """Palette name with the smallest CIE76 delta E to hex_colour, and that delta E."""
    target = _lab(hex_rgb(hex_colour))
    best = min(PALETTE.items(), key=lambda kv: math.dist(target, _lab(hex_rgb(kv[1]))))
    return best[0], math.dist(target, _lab(hex_rgb(best[1])))


def nearest_palette_with_contrast(hex_colour: str, backgrounds: List[str], minimum: float = 4.5) -> Tuple[str, float]:
    """Nearest palette entry whose contrast with every (palette) background is at least minimum."""
    target = _lab(hex_rgb(hex_colour))
    ok = [(n, h) for n, h in PALETTE.items() if all(contrast(h, bg) >= minimum for bg in backgrounds)]
    if not ok:
        return nearest_palette(hex_colour)
    best = min(ok, key=lambda kv: math.dist(target, _lab(hex_rgb(kv[1]))))
    return best[0], math.dist(target, _lab(hex_rgb(best[1])))


def _luminance(h: str) -> float:
    def lin(c: int) -> float:
        c2 = c / 255
        return c2 / 12.92 if c2 <= 0.03928 else ((c2 + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in hex_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """WCAG 2.x contrast ratio of two hex colours."""
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# Type scale for desktop clients: --base-size sets the body size in points and every role scales with it
# (the web body, 16px, is 12 pt, which looks large in the Java client; 10 pt suits dense Forms screens).
FONT_SCALE = 1.0
MIN_POINTS = 8


def px_to_forms_size(px: str) -> int:
    """CSS px to Forms FontSize (hundredths of a point; 1px = 0.75pt), scaled by --base-size."""
    return max(MIN_POINTS, int(round(float(px.rstrip("px")) * 0.75 * FONT_SCALE))) * 100


def _attr(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;").replace("\n", "&#10;")


def build_olb(prefix: str, tokens: Dict[str, str], colour: Dict[str, str]) -> str:
    """Object library XML with visual attributes and property classes."""
    tab: List[str] = []
    for role, (bg, fg, size, bold) in ROLES.items():
        tab.append(f'      <VisualAttribute Name="{prefix}_VA_{role}" VisualAttributeType="Common" '
                   f'BackColor="{colour[bg]}" ForegroundColor="{colour[fg]}" FontName="BC Sans" '
                   f'FontSize="{px_to_forms_size(tokens[size])}" FontWeight="{"Bold" if bold else "Medium"}" '
                   f'FontStyle="Plain" FontSpacing="Normal" Comment="{_attr(f"bg {bg} {tokens[bg]}, fg {fg} {tokens[fg]}")}"/>')
    body = px_to_forms_size(tokens["text-body"])
    small = px_to_forms_size(tokens["text-body-sm"])
    font = f'FontName="BC Sans" FontSize="{body}" FontStyle="Plain" FontSpacing="Normal"'
    prompt = (f'PromptForegroundColor="{colour["text-primary"]}" PromptFontName="BC Sans" PromptFontSize="{small}" '
              f'PromptFontWeight="Bold"')
    classes = {
        "TEXT_ITEM": f'{font} FontWeight="Medium" BackColor="{colour["surface-white"]}" ForegroundColor="{colour["text-primary"]}" Height="28" Bevel="Lowered" {prompt}',
        "DISPLAY_ITEM": f'{font} FontWeight="Medium" BackColor="{colour["surface-default"]}" ForegroundColor="{colour["text-primary"]}" Height="28" Bevel="None" {prompt}',
        "BUTTON_PRIMARY": f'{font} FontWeight="Bold" BackColor="{colour["brand-primary"]}" ForegroundColor="{colour["text-invert"]}" Height="32"',
        "BUTTON_SECONDARY": f'{font} FontWeight="Bold" BackColor="{colour["surface-white"]}" ForegroundColor="{colour["brand-primary"]}" Height="32"',
        "BUTTON_DANGER": f'{font} FontWeight="Bold" BackColor="{colour["danger"]}" ForegroundColor="{colour["text-invert"]}" Height="32"',
        "CANVAS": f'BackColor="{colour["surface-default"]}"',
        "TAB_CANVAS": f'BackColor="{colour["surface-default"]}" FontName="BC Sans" FontSize="{body}"',
    }
    for name, props in classes.items():
        tab.append(f'      <PropertyClass Name="{prefix}_PC_{name}" {props}/>')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Module version="141020000" xmlns="http://xmlns.oracle.com/Forms">\n'
            f'  <ObjectLibrary Name="{prefix}_THEME">\n'
            f'    <ObjectLibraryTab Name="{prefix}_STANDARD" Label="BC Gov design system">\n'
            + "\n".join(tab) + "\n"
            "    </ObjectLibraryTab>\n  </ObjectLibrary>\n</Module>\n")


def build_pld(prefix: str, tokens: Dict[str, str], colour: Dict[str, str], mode: str) -> str:
    """PL/SQL library source: constants and run-time helpers."""
    p = prefix.lower()
    names = sorted(t for t in tokens if tokens[t].startswith("#"))
    consts = "\n".join(f"  c_{t.replace('-', '_')} CONSTANT VARCHAR2(7) := '{tokens[t].upper()}';  -- palette {colour[t]}"
                       for t in names)
    pal_cases = "\n".join(f"      WHEN '{tokens[t].upper()}' THEN RETURN '{colour[t]}';" for t in names)
    roles = "\n".join(f"      WHEN '{r}' THEN p_bg := c_{bg.replace('-', '_')}; p_fg := c_{fg.replace('-', '_')}; "
                      f"p_size := {px_to_forms_size(tokens[size])}; p_bold := {'TRUE' if bold else 'FALSE'};"
                      for r, (bg, fg, size, bold) in ROLES.items())
    return f"""PACKAGE {p}_theme IS
  -- Generated by bc-gov-design-system scripts/generate_oracle_forms_theme.py from colors_and_type.css.
  -- Do not edit by hand; regenerate. Colour tokens (exact hex; the comment is the Forms palette match):
{consts}
  c_font CONSTANT VARCHAR2(30) := 'BC Sans';
  -- How colours are written at run time: 'RGB255' draws the exact token colour ('r1g51b102', values 0-255;
  -- verified in FSAL 14.1.2); 'PALETTE' uses the nearest palette name. Hex strings are ignored at run time.
  g_colour_mode VARCHAR2(10) := '{mode.upper()}';
  FUNCTION colour_spec(p_hex IN VARCHAR2) RETURN VARCHAR2;
  PROCEDURE role_style(p_role IN VARCHAR2, p_bg OUT VARCHAR2, p_fg OUT VARCHAR2, p_size OUT NUMBER, p_bold OUT BOOLEAN);
  PROCEDURE apply_item(p_item IN VARCHAR2, p_role IN VARCHAR2);
  PROCEDURE apply_canvas(p_canvas IN VARCHAR2, p_role IN VARCHAR2 DEFAULT 'CANVAS');
  PROCEDURE mark_current_item;
  PROCEDURE unmark_item(p_item IN VARCHAR2, p_role IN VARCHAR2 DEFAULT 'TEXT');
END;

PACKAGE BODY {p}_theme IS
  FUNCTION palette_name(p_hex IN VARCHAR2) RETURN VARCHAR2 IS
  BEGIN
    CASE UPPER(p_hex)
{pal_cases}
      ELSE RETURN 'black';
    END CASE;
  END;

  FUNCTION colour_spec(p_hex IN VARCHAR2) RETURN VARCHAR2 IS
    r NUMBER := TO_NUMBER(SUBSTR(p_hex, 2, 2), 'XX');
    g NUMBER := TO_NUMBER(SUBSTR(p_hex, 4, 2), 'XX');
    b NUMBER := TO_NUMBER(SUBSTR(p_hex, 6, 2), 'XX');
  BEGIN
    IF g_colour_mode = 'RGB255' THEN
      RETURN 'r' || r || 'g' || g || 'b' || b;
    END IF;
    RETURN palette_name(p_hex);
  END;

  PROCEDURE role_style(p_role IN VARCHAR2, p_bg OUT VARCHAR2, p_fg OUT VARCHAR2, p_size OUT NUMBER, p_bold OUT BOOLEAN) IS
  BEGIN
    CASE UPPER(p_role)
{roles}
      ELSE p_bg := c_surface_white; p_fg := c_text_primary; p_size := {px_to_forms_size(tokens['text-body'])}; p_bold := FALSE;
    END CASE;
  END;

  PROCEDURE apply_item(p_item IN VARCHAR2, p_role IN VARCHAR2) IS
    v_bg VARCHAR2(7); v_fg VARCHAR2(7); v_size NUMBER; v_bold BOOLEAN;
  BEGIN
    role_style(p_role, v_bg, v_fg, v_size, v_bold);
    SET_ITEM_PROPERTY(p_item, BACKGROUND_COLOR, colour_spec(v_bg));
    SET_ITEM_PROPERTY(p_item, FOREGROUND_COLOR, colour_spec(v_fg));
    SET_ITEM_PROPERTY(p_item, FONT_NAME, c_font);
    SET_ITEM_PROPERTY(p_item, FONT_SIZE, v_size);  -- hundredths of a point, like FontSize in XML (1200 = 12 pt)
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

  -- Forms has no CSS focus ring: call from WHEN-NEW-ITEM-INSTANCE to tint the current item,
  -- and unmark_item from POST-TEXT-ITEM to restore it.
  -- A library cannot use bind references (:SYSTEM.x, :block.item): read them with NAME_IN.
  PROCEDURE mark_current_item IS
    v_item VARCHAR2(200) := NAME_IN('SYSTEM.CURSOR_ITEM');
  BEGIN
    IF GET_ITEM_PROPERTY(v_item, ITEM_TYPE) IN ('TEXT ITEM', 'LIST') THEN
      apply_item(v_item, 'CURRENT_ITEM');
    END IF;
  END;

  PROCEDURE unmark_item(p_item IN VARCHAR2, p_role IN VARCHAR2 DEFAULT 'TEXT') IS
  BEGIN
    apply_item(p_item, p_role);
  END;
END;
"""


def build_mapping(prefix: str, tokens: Dict[str, str], colour: Dict[str, str], dist: Dict[str, float]) -> str:
    """Markdown report: token -> palette, delta E, and contrast for every role pair."""
    rows = ["| Token | Hex | Palette | Palette hex | Delta E |", "|---|---|---|---|---:|"]
    for t in sorted(k for k in tokens if tokens[k].startswith("#")):
        rows.append(f"| `{t}` | `{tokens[t]}` | `{colour[t]}` | `{PALETTE[colour[t]]}` | {dist[t]:.1f} |")
    pairs = ["| Role | Background / foreground | Contrast exact | Contrast palette | AA (4.5:1) on palette |",
             "|---|---|---:|---:|---|"]
    for role, (bg, fg, _size, _bold) in ROLES.items():
        exact = contrast(tokens[bg], tokens[fg])
        mapped = contrast(PALETTE[colour[bg]], PALETTE[colour[fg]])
        pairs.append(f"| `{prefix}_VA_{role}` | `{bg}` / `{fg}` | {exact:.2f} | {mapped:.2f} | {'pass' if mapped >= 4.5 else '**fail**'} |")
    return (f"# {prefix} theme: token to Forms palette mapping\n\nGenerated by `generate_oracle_forms_theme.py`. "
            "Delta E is CIE76 (under about 10 reads as the same colour family; over 20 is a visibly different colour).\n\n"
            + "\n".join(rows) + "\n\n## Contrast of each role\n\n" + "\n".join(pairs) + "\n")


def main(argv: Optional[List[str]] = None) -> int:
    """Parse the tokens and write the three files."""
    ap = argparse.ArgumentParser(description="Generate the BC Gov design system theme for Oracle Forms.")
    ap.add_argument("--out", required=True)
    ap.add_argument("--prefix", default="BCDS")
    ap.add_argument("--css", default=str(ASSETS / "colors_and_type.css"))
    ap.add_argument("--runtime-colours", default="rgb255", choices=["rgb255", "palette"])
    ap.add_argument("--base-size", type=float, default=None,
                    help="Body text size in points (default: the web body size, 12 pt); other roles scale with it")
    args = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,9}", args.prefix):
        print("--prefix: 1-10 letters, digits or underscores, starting with a letter", file=sys.stderr)
        return 2
    prefix = args.prefix.upper()
    tokens = parse_tokens(Path(args.css).read_text(encoding="utf-8"))
    global FONT_SCALE
    if args.base_size is not None:
        if not 8 <= args.base_size <= 16:
            print("--base-size: 8 to 16 points", file=sys.stderr)
            return 2
        FONT_SCALE = args.base_size / (float(tokens["text-body"].rstrip("px")) * 0.75)
    needed = {t for role in ROLES.values() for t in role[:3]}
    missing = sorted(needed - tokens.keys())
    if missing:
        print(f"Missing tokens in {args.css}: {missing}", file=sys.stderr)
        return 1
    colour, dist = {}, {}
    for t, v in tokens.items():
        if v.startswith("#"):
            colour[t], dist[t] = nearest_palette(v)
    # Keep every role readable: a foreground whose nearest match drops below AA (4.5:1) on a role's
    # background, while the exact web pair passes, moves to the nearest match that passes on all of them.
    adjusted = []
    for fg in sorted({r[1] for r in ROLES.values()}):
        pairs = [bg for bg, f, _s, _b in ROLES.values() if f == fg and contrast(tokens[bg], tokens[fg]) >= 4.5]
        if any(contrast(PALETTE[colour[fg]], PALETTE[colour[bg]]) < 4.5 for bg in pairs):
            colour[fg], dist[fg] = nearest_palette_with_contrast(tokens[fg], [PALETTE[colour[bg]] for bg in pairs])
            adjusted.append(fg)
    if adjusted:
        print(f"Adjusted for contrast: {', '.join(adjusted)}")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = prefix.lower() + "_theme"
    (out / f"{stem}_olb.xml").write_text(build_olb(prefix, tokens, colour), encoding="utf-8")
    (out / f"{stem}.pld").write_text(build_pld(prefix, tokens, colour, args.runtime_colours), encoding="utf-8")
    (out / f"{stem}_mapping.md").write_text(build_mapping(prefix, tokens, colour, dist), encoding="utf-8")
    for f in (f"{stem}_olb.xml", f"{stem}.pld", f"{stem}_mapping.md"):
        print(f"Wrote {out / f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
