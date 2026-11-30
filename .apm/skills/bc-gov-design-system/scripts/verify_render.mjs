#!/usr/bin/env node
// Optional runtime checks. Install playwright in the consuming project.
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const args = process.argv.slice(2);
const url = args[args.indexOf('--url') + 1];
const mode = args.includes('--mode') ? args[args.indexOf('--mode') + 1] : 'core';
const fragment = args.includes('--fragment');
if (!['core', 'react', 'blazor', 'sharepoint'].includes(mode)) { console.error('Invalid --mode'); process.exit(1); }
if (!args.includes('--url') || !url || !/^(https?:|file:)/.test(url)) {
  console.error('Usage: node verify_render.mjs --url <http(s)://...|file:///...> [--full-page] [--mode core|react|blazor|sharepoint] [--fragment]'); process.exit(1);
}
const require = createRequire(pathToFileURL(resolve(process.cwd(), 'package.json')));
let chromium;
try { ({ chromium } = require('playwright')); } catch { console.error('Install playwright in the consumer project to run browser checks.'); process.exit(1); }
let AxeBuilder;
try { AxeBuilder = require('@axe-core/playwright').default; } catch { console.warn('Optional @axe-core/playwright unavailable; contrast was not verified.'); }
let failures = 0;
const fail = message => { console.error(`ERROR: ${message}`); failures++; };
const browser = await chromium.launch({ headless: true });
try {
  for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
    const page = await browser.newPage({ viewport });
    await page.goto(url, { waitUntil: 'networkidle' });
    const data = await page.evaluate(async () => {
      await document.fonts.ready;
      const faces = [...document.fonts].filter(f => /bc sans/i.test(f.family));
      const elements = [...document.querySelectorAll('body, h1, h2, h3, h4, h5, h6, button, input, select, textarea, p, li, td, th, a, label, span, div')].filter(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && ([...e.childNodes].some(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim()) || e.matches('input, select, textarea, button')); }).map(e => ({ tag: e.tagName, family: getComputedStyle(e).fontFamily }));
      const logo = document.querySelector('img[alt="Government of British Columbia"]');
      return { fonts: document.fonts.check('16px "BC Sans"'), faces: faces.map(f => f.status), elements,
        logo: logo && { complete: logo.complete, width: logo.naturalWidth, box: logo.getBoundingClientRect().toJSON() },
        overflow: document.documentElement.scrollWidth > innerWidth,
        acknowledgement: /indigenous|first nations|traditional territor/i.test(document.querySelector('footer')?.innerText || '') };
    });
    if (!fragment && (!data.fonts || !data.faces.includes('loaded'))) fail(`${viewport.width}px: BC Sans font face did not load`);
    if (fragment && !data.faces.includes('loaded')) console.warn(`${viewport.width}px: BC Sans face not proven loaded in fragment host; verify host font availability.`);
    for (const { tag, family } of data.elements) if (family && !/^['"]?BC Sans/i.test(family)) fail(`${viewport.width}px: ${tag} does not use BC Sans first (${family})`);
    if (data.logo && (!data.logo.complete || !data.logo.width || data.logo.box.width > 166 || data.logo.box.height > 64)) fail(`${viewport.width}px: logo missing, broken or oversized`);
    if (args.includes('--full-page') && !data.logo) fail(`${viewport.width}px: required logo not found`);
    if (args.includes('--full-page') && !data.acknowledgement) fail(`${viewport.width}px: acknowledgment not found in footer`);
    if (data.overflow) fail(`${viewport.width}px: horizontal overflow`);
    for (let i = 0; i < 10; i++) {
      await page.keyboard.press('Tab');
      const focus = await page.evaluate(() => { const e = document.activeElement; if (!e || e === document.body) return null; const s = getComputedStyle(e); return { tag: e.tagName, visible: e.matches(':focus-visible'), width: parseFloat(s.outlineWidth), style: s.outlineStyle, color: s.outlineColor, shadow: s.boxShadow }; });
      if (focus) {
        const outline = focus.width > 0 && focus.style !== 'none';
        const shadow = focus.shadow && focus.shadow !== 'none';
        if (!focus.visible || (mode === 'react' ? !outline && !shadow : !outline || focus.color !== 'rgb(46, 93, 215)')) fail(`${viewport.width}px: focus indicator on ${focus.tag} is missing or incorrect`);
        if (mode === 'react' && shadow && !outline) console.warn(`${viewport.width}px: inspect ${focus.tag} box-shadow focus indicator for visibility and contrast.`);
      }
    }
    if (AxeBuilder) {
      const results = await new AxeBuilder({ page }).withTags(['wcag2aa', 'wcag21aa']).analyze();
      for (const violation of results.violations) fail(`${viewport.width}px: axe ${violation.id}: ${violation.help} (${violation.nodes.length} nodes)`);
    }
    await page.close();
  }
} catch (e) { fail(e.message); } finally { await browser.close(); }
if (!failures) console.log('Rendered checks passed; manual accessibility review remains necessary.');
process.exitCode = failures ? 1 : 0;
