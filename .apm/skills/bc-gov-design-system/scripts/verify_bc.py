#!/usr/bin/env python3
"""Practical static checks for BC design output; manual acceptance review remains required."""
import argparse
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--mode', required=True, choices=['core', 'react', 'blazor', 'pptx', 'sharepoint'])
parser.add_argument('--target', required=True, type=Path)
parser.add_argument('--full-page', action='store_true')
parser.add_argument('--json', action='store_true')
a = parser.parse_args()
issues = []

def issue(path, text, pos, message, severity='error'):
    issues.append({'file': str(path), 'line': text.count('\n', 0, pos) + 1, 'severity': severity, 'message': message})

def find(path, text, pattern, message, flags=0, severity='error'):
    for m in re.finditer(pattern, text, flags):
        issue(path, text, m.start(), message, severity)

def missing(path, text, condition, message):
    if not condition:
        issue(path, text, 0, message)

if not a.target.exists():
    parser.error(f'target does not exist: {a.target}')
root = a.target if a.target.is_dir() else a.target.parent
suffixes = {'.html', '.htm', '.aspx', '.razor', '.cshtml', '.css', '.js', '.jsx', '.ts', '.tsx'}
files = [p for p in a.target.rglob('*') if p.is_file() and p.suffix.lower() in suffixes and not any(x in p.parts for x in ('node_modules', 'bin', 'obj', '.git'))] if a.target.is_dir() else [a.target]
texts = {}
for p in files:
    if p.suffix.lower() == '.pptx':
        continue
    try:
        texts[p] = p.read_text(encoding='utf-8')
    except (UnicodeError, OSError) as e:
        issue(p, '', 0, f'Cannot read text: {e}')
combined = '\n'.join(texts.values())
if not files:
    issue(a.target, '', 0, 'No supported source files found')

if a.mode != 'pptx':
    for p, s in texts.items():
        find(p, s, r'[\U0001f300-\U0001faff\u2600-\u27bf]', 'Unicode emoji or symbol: use an approved icon')
        for m in re.finditer(r'<(h[1-6]|button)\b[^>]*>([^<>]+)</\1\s*>', s, re.I):
            label = re.sub(r'\b(?:BC|B\.C\.|GCPE|TDD|ID|URL|PDF|FAQ|SPFx|ARIA|WCAG|HTML|CSS)\b', '', m.group(2))
            words = re.findall(r'\b[A-Za-z]+\b', label)
            if len(words) >= 2 and all(w[0].isupper() for w in words):
                issue(p, s, m.start(), 'Possible title case label; review sentence case', 'warning')
        for m in re.finditer(r'<img\b[^>]*bc-logo[^>]*>', s, re.I):
            tag = m.group()
            if not re.search(r'bc-logo[^\s"\']*\.png(?:[?#][^"\']*)?["\']', tag, re.I) or not re.search(r'alt\s*=\s*["\']Government of British Columbia["\']', tag, re.I):
                issue(p, s, m.start(), 'BC logo must be PNG with the prescribed alt text')
        find(p, s, r'bc-logo[^\s"\']*\.svg', 'BC logo must be PNG', re.I)

if a.mode == 'core':
    missing(a.target, combined, bool(re.search(r'@font-face[\s\S]*?BC Sans|colors_and_type\.css', combined, re.I)), 'Add BC Sans @font-face or link colors_and_type.css')
    for p, s in texts.items():
        for m in re.finditer(r'url\(\s*["\']?([^\s)"\']+)["\']?\s*\)|(?:src|href)\s*=\s*["\']([^"\']*bc-logo\.png)["\']', s, re.I):
            url = (m.group(1) or m.group(2)).split('?')[0].split('#')[0]
            if not re.search(r'\.(?:woff2?|ttf|otf|png)$', url, re.I) or re.match(r'^(?:https?:|data:|//)', url, re.I): continue
            resolved = root / url.lstrip('/') if url.startswith('/') else p.parent / url
            if not resolved.is_file(): issue(p, s, m.start(), f'Asset not found: {url}')
        for m in re.finditer(r'#[\da-fA-F]{3,8}\b', s):
            # Token declarations are permitted; ignore HTML anchor IDs and comments.
            start = s.rfind('{', 0, m.start()); end = s.rfind('}', 0, m.start())
            selector_start = max(s.rfind('}', 0, start), s.rfind('<style', 0, start))
            selector = s[selector_start + 1:start] if start > end else ''
            line = s[s.rfind('\n', 0, m.start()) + 1:m.start()]
            if ':root' in selector and re.search(r'--[\w-]+\s*:', line): continue
            if re.search(r'(?:href|id)\s*=\s*["\']$', line): continue
            if start > end or re.search(r'style\s*=\s*["\'][^"\']*$', line): issue(p, s, m.start(), 'Raw color outside :root token definitions')
    # Inspect ordinary color declarations, not custom-property definitions or selectors.
    color_properties = r"(?:color|background(?:-color)?|border(?:-color|-top|-right|-bottom|-left)?|outline(?:-color)?|fill|stroke|box-shadow|text-shadow)"
    literal = r"(?:\b(?:rgb|rgba|hsl|hsla|hwb|lab|lch|oklab|oklch|color)\s*\(|\b(?:white|black|navy|red|blue|green|gray|grey|yellow|orange|purple|pink|silver|maroon|teal|aqua|fuchsia|lime|olive)\b)"
    for p, s in texts.items():
        for m in re.finditer(r"(?<![-\w])" + color_properties + r"\s*:\s*([^;{}]+)", s, re.I):
            if re.search(literal, m.group(1), re.I):
                issue(p, s, m.start(), 'Use design token variables instead of literal colors')
    if a.full_page:
        missing(a.target, combined, bool(re.search(r'Indigenous|First Nations|traditional territor', combined, re.I)), 'Add Indigenous acknowledgment footer')
        for color in ('252423', 'FBD389'):
            missing(a.target, combined, color.lower() in combined.lower(), f'Footer color #{color} not found; check linked token files manually')

if a.mode == 'react':
    missing(a.target, combined, '@bcgov/bc-sans/css/BC_Sans.css' in combined, 'Import BC Sans in the app entry or layout')
    if 'colors_and_type.css' in combined and '@bcgov/design-system-react-components' in combined: issue(a.target, combined, 0, 'Avoid importing colors_and_type.css with the React package')
    for p, s in texts.items():
        find(p, s, r'@bcgov/design-system-react-components/', 'Import from the package root')
        find(p, s, r'<Button\b[^>]*\bonClick\s*=', 'Use onPress on Button', re.S)
        find(p, s, r'<(?:TextField|TextArea|Checkbox|Radio|Select)\b[^>]*\brequired(?:\s|=|/|>)', 'Use isRequired on design-system input', re.S)
        find(p, s, r'<Form\b[^>]*>[\s\S]*?<(?:button|input)\b', 'Avoid raw controls inside Form')
        find(p, s, r'<[\w.-]+\b[^>]*className\s*=\s*["\']bcds-', 'Review className overrides on BCDS components', re.S)

if a.mode == 'blazor':
    missing(a.target, combined, 'colors_and_type.css' in combined, 'Link colors_and_type.css in app layout')
    faces = re.findall(r'@font-face\s*\{([^}]*)\}', combined, re.I | re.S)
    for weight, style in [('400','normal'),('700','normal'),('400','italic'),('700','italic')]:
        ok = any(re.search(r'font-weight\s*:\s*'+weight+r'\b', f, re.I) and (re.search(r'font-style\s*:\s*'+style+r'\b', f, re.I) or style == 'normal' and not re.search(r'font-style\s*:', f, re.I)) for f in faces)
        missing(a.target, combined, ok, f'Missing BC Sans font face {weight} {style}; check linked stylesheets')
    for p, s in texts.items():
        if p.suffix == '.razor' or p.name.endswith('.razor.css'):
            find(p, s, r'#[\da-fA-F]{3,8}\b', 'Use CSS custom properties instead of raw color')
            if re.search(r'accordion', s, re.I) and 'aria-expanded' not in s: issue(p,s,0,'Accordion needs aria-expanded')
            if 'aria-invalid' in s and 'aria-describedby' not in s: issue(p,s,0,'Invalid inputs need aria-describedby')

if a.mode == 'sharepoint':
    for p, s in texts.items():
        static = bool(re.search(r'<html\b', s, re.I))
        if static:
            missing(p,s,bool(re.search(r'<head\b[^>]*>[\s\S]*?<style\b',s,re.I)),'Static page needs a style block in head')
            missing(p,s,'bc-logo.png' in s.lower(),'Static page needs BC logo PNG')
            missing(p,s,bool(re.search(r'Indigenous|First Nations|traditional territor',s,re.I)),'Static page needs acknowledgment footer')
        else:
            find(p,s,r'<(?:link|style)\b|var\(\s*--','Inline fragment cannot use link, style, or CSS variables',re.I)
            for value in ('BC Sans','#2D2D2D','#255A90','#013366'):
                missing(p,s,value.lower() in s.lower(),f'Inline fragment missing {value}; check applicability')
        for m in re.finditer(r'<a\b[^>]*href\s*=\s*["\']([^"\']+)["\'][^>]*>',s,re.I):
            url=m.group(1)
            if (re.match(r'https?://',url,re.I) or re.search(r'\.(?:pdf|docx|xlsx)(?:[?#]|$)',url,re.I)) and not re.search(r'target\s*=\s*["\']_blank["\']',m.group(),re.I): issue(p,s,m.start(),'External or download link needs target="_blank"')

if a.mode == 'pptx':
    for p,s in texts.items():
        find(p,s,r'["\']#[0-9a-fA-F]{3,8}["\']','PPTX color must omit #')
        find(p,s,r'["\'][0-9a-fA-F]{8}["\']','Do not encode opacity in hex')
        find(p,s,'•','Use bullet options instead of Unicode bullets')
        find(p,s,'ROUNDED_RECTANGLE','Use rectangle shapes')
        find(p,s,r'\bshadow\s*:\s*(?!mkShadow\s*\(|\{)([A-Za-z_$][\w$]*)', 'Review reused shadow object; use a fresh shadow per shape')
        for m in re.finditer(r'\baddImage\s*\(\s*\{([^{}]*)\}', s, re.S):
            if not re.search(r'\baltText\s*:', m.group(1)):
                issue(p, s, m.start(), 'Image should include altText')
        for color in ('252423', 'FBD389'):
            if color.lower() not in s.lower():
                issue(p, s, 0, f'Expected deck token {color} not found in generator; verify slide usage', 'warning')

    decks = [a.target] if a.target.suffix.lower() == '.pptx' else ([p for p in a.target.rglob('*.pptx')] if a.target.is_dir() else [])
    for deck in decks:
        try:
            with zipfile.ZipFile(deck) as archive:
                slides = [n for n in archive.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)]
                if not slides: issue(deck, '', 0, 'No slide XML found in deck')
                xml = ' '.join(archive.read(n).decode('utf-8', errors='replace') for n in slides)
                for color in ('252423', 'FBD389'):
                    if color.lower() not in xml.lower(): issue(deck, '', 0, f'Expected color {color} not found in slide XML; inspect theme colors manually', 'warning')
        except (OSError, zipfile.BadZipFile) as e:
            issue(deck, '', 0, f'Cannot read PowerPoint file: {e}')
            continue
        result = subprocess.run([sys.executable, '-m', 'markitdown', str(deck)], capture_output=True, text=True)
        if result.returncode:
            issue(deck,'',0,'markitdown unavailable or failed; inspect slides manually', 'warning')
        else:
            missing(deck,result.stdout,bool(result.stdout.strip()),'No slide text extracted')
            find(deck,result.stdout,r'\b(?:lorem|ipsum|xxxx)\b','Placeholder text found',re.I)

if a.json:
    print(json.dumps({'issues': issues, 'passed': not any(i['severity'] == 'error' for i in issues)}, indent=2))
else:
    for i in issues: print(f"{i['file']}:{i['line']}: {i['severity']}: {i['message']}")
    if not issues: print('Static checks passed; complete the mode acceptance review manually.')
sys.exit(1 if any(i['severity'] == 'error' for i in issues) else 0)
