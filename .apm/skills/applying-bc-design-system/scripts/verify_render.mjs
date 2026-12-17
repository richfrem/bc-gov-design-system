#!/usr/bin/env node
/**
 * Purpose: verify rendered B.C. Design System output at desktop and mobile widths.
 * Needs: consumer-installed Playwright, optional @axe-core/playwright, Python 3,
 * and scripts/source_resolver.py. Inputs are a URL and consumer project root.
 * Usage: node scripts/verify_render.mjs --url <url> --project-root <root>
 *        [--mode core|react|blazor|sharepoint] [--full-page] [--fragment].
 * Index: parseArguments, resolveSourceProvenance, collectFocusState,
 * auditViewport, main. The script never installs dependencies.
 */

import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const supportedModes = new Set(["core", "react", "blazor", "sharepoint"]);

/**
 * Parse required and optional command-line values.
 *
 * @param {string[]} argv - Command-line arguments after the Node script.
 * @returns {{url: string, mode: string, projectRoot: string, fullPage: boolean, fragment: boolean}}
 *   Parsed options.
 */
function parseArguments(argv) {
  const read = (name) => {
    const index = argv.indexOf(name);
    return index >= 0 ? argv[index + 1] : undefined;
  };
  const url = read("--url");
  const mode = read("--mode") || "core";
  if (!url || !/^(https?:|file:)/.test(url) || !supportedModes.has(mode)) {
    throw new Error(
      "Usage: node verify_render.mjs --url <http(s)://...|file:///...> " +
      "--project-root <root> [--mode core|react|blazor|sharepoint] " +
      "[--full-page] [--fragment]",
    );
  }
  return {
    url,
    mode,
    projectRoot: resolve(read("--project-root") || process.cwd()),
    fullPage: argv.includes("--full-page"),
    fragment: argv.includes("--fragment"),
  };
}

/**
 * Resolve and report the authoritative source without changing the consumer.
 *
 * @param {string} projectRoot - Consumer project root.
 * @returns {{path: string, description?: string}} Resolved provenance.
 */
function resolveSourceProvenance(projectRoot) {
  const python = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
  const scriptDirectory = resolve(fileURLToPath(new URL(".", import.meta.url)));
  const resolver = resolve(scriptDirectory, "source_resolver.py");
  const output = execFileSync(
    python,
    [resolver, "--project-root", projectRoot, "--resource", "design-tokens-css"],
    { encoding: "utf8" },
  );
  const provenance = JSON.parse(output);
  console.log(`Token source: ${provenance.path}`);
  if (provenance.description) console.warn(provenance.description);
  return provenance;
}

/**
 * Return a serializable snapshot of the active element's focus indicator.
 *
 * @param {import("playwright").Page} page - Browser page under test.
 * @returns {Promise<object|null>} Focus state.
 */
async function collectFocusState(page) {
  return page.evaluate(() => {
    const element = document.activeElement;
    if (!element || element === document.body) return null;
    const style = getComputedStyle(element);
    return {
      tag: element.tagName,
      visible: element.matches(":focus-visible"),
      width: Number.parseFloat(style.outlineWidth),
      style: style.outlineStyle,
      shadow: style.boxShadow,
    };
  });
}

/**
 * Audit one rendered viewport.
 *
 * @param {import("playwright").Page} page - Browser page under test.
 * @param {{width: number, height: number}} viewport - Current viewport.
 * @param {object} options - Parsed command-line options.
 * @param {Function|undefined} AxeBuilder - Optional axe constructor.
 * @param {(message: string) => void} fail - Failure recorder.
 * @returns {Promise<object>} Render snapshot.
 */
async function auditViewport(page, viewport, options, AxeBuilder, fail) {
  let focusPassed = true;
  let axePassed = true;
  await page.goto(options.url, { waitUntil: "networkidle" });
  const snapshot = await page.evaluate(() => {
    document.fonts.ready;
    return Promise.resolve(document.fonts.ready).then(() => {
      const faces = [...document.fonts].filter((face) => /bc sans/i.test(face.family));
      const elements = [
        ...document.querySelectorAll(
          "body, h1, h2, h3, h4, h5, h6, button, input, select, textarea, p, li, td, th, a, label, span, div",
        ),
      ]
        .filter((element) => {
          const rect = element.getBoundingClientRect();
          const style = getComputedStyle(element);
          return (
            rect.width > 0 &&
            rect.height > 0 &&
            style.visibility !== "hidden" &&
            style.display !== "none" &&
            ([...element.childNodes].some(
              (node) => node.nodeType === Node.TEXT_NODE && node.textContent.trim(),
            ) ||
              element.matches("input, select, textarea, button"))
          );
        })
        .map((element) => ({
          tag: element.tagName,
          family: getComputedStyle(element).fontFamily,
        }));
      const logo = document.querySelector(
        'img[alt="Government of British Columbia"], svg[aria-label="Government of British Columbia"]',
      );
      return {
        fonts: document.fonts.check('16px "BC Sans"'),
        faces: faces.map((face) => face.status),
        elements,
        logo: Boolean(logo),
        overflow: document.documentElement.scrollWidth > innerWidth,
        acknowledgement:
          /indigenous|first nations|traditional territor/i.test(
            document.querySelector("footer")?.innerText || "",
          ),
      };
    });
  });

  if (!options.fragment && (!snapshot.fonts || !snapshot.faces.includes("loaded"))) {
    fail(`${viewport.width}px: BC Sans did not load`);
  }
  if (options.fragment && !snapshot.faces.includes("loaded")) {
    console.warn(`${viewport.width}px: fragment host BC Sans loading requires manual review`);
  }
  for (const { tag, family } of snapshot.elements) {
    if (family && !/^["']?BC Sans/i.test(family)) {
      fail(`${viewport.width}px: ${tag} does not use BC Sans first (${family})`);
    }
  }
  if (options.fullPage && !snapshot.logo) fail(`${viewport.width}px: approved BC logo not found`);
  if (options.fullPage && !snapshot.acknowledgement) {
    fail(`${viewport.width}px: Indigenous acknowledgment not found in footer`);
  }
  if (snapshot.overflow) fail(`${viewport.width}px: horizontal overflow`);

  for (let index = 0; index < 10; index += 1) {
    await page.keyboard.press("Tab");
    const focus = await collectFocusState(page);
    if (!focus) continue;
    const outline = focus.width > 0 && focus.style !== "none";
    const shadow = focus.shadow && focus.shadow !== "none";
    if (!focus.visible || (!outline && !shadow)) {
      focusPassed = false;
      fail(`${viewport.width}px: focus indicator on ${focus.tag} is missing`);
    }
  }

  if (AxeBuilder) {
    const results = await new AxeBuilder({ page })
      .withTags(["wcag2aa", "wcag21aa", "wcag22aa"])
      .analyze();
    for (const violation of results.violations) {
      axePassed = false;
      fail(
        `${viewport.width}px: axe ${violation.id}: ${violation.help} ` +
        `(${violation.nodes.length} nodes)`,
      );
    }
  }
  return {
    viewport: `${viewport.width}x${viewport.height}`,
    font: snapshot.fonts && snapshot.faces.includes("loaded") ? "AUTOMATED_PASS" : "AUTOMATED_FAIL",
    overflow: snapshot.overflow ? "AUTOMATED_FAIL" : "AUTOMATED_PASS",
    focus: focusPassed ? "AUTOMATED_PASS" : "AUTOMATED_FAIL",
    axe: AxeBuilder ? (axePassed ? "AUTOMATED_PASS" : "AUTOMATED_FAIL") : "NOT_TESTED",
    manual: [
      "Focus not obscured",
      "Target size",
      "Keyboard interaction",
      "Accessible authentication when applicable",
      "Dragging alternatives when applicable",
      "Screen-reader behavior",
      "Zoom and reflow",
      "Content meaning and usability",
    ],
  };
}

/**
 * Run the browser and fail for unavailable consumer dependencies.
 *
 * @param {string[]} [argv=process.argv.slice(2)] - Command-line arguments.
 * @returns {Promise<void>}
 */
async function main(argv = process.argv.slice(2)) {
  const options = parseArguments(argv);
  resolveSourceProvenance(options.projectRoot);
  const consumerRequire = createRequire(
    pathToFileURL(resolve(options.projectRoot, "package.json")),
  );
  let chromium;
  try {
    ({ chromium } = consumerRequire("playwright"));
  } catch {
    throw new Error(
      "Install playwright in the consuming project to run rendered checks. " +
      "No browser validation was performed.",
    );
  }
  let AxeBuilder;
  try {
    AxeBuilder = consumerRequire("@axe-core/playwright").default;
  } catch {
    console.warn("Optional @axe-core/playwright is unavailable; axe checks were not run.");
  }

  let failures = 0;
  const fail = (message) => {
    console.error(`ERROR: ${message}`);
    failures += 1;
  };
  const reports = [];
  let browser;
  try {
    browser = await chromium.launch({ headless: true });
    for (const viewport of [
      { width: 1440, height: 900 },
      { width: 390, height: 844 },
    ]) {
      const page = await browser.newPage({ viewport });
      reports.push(await auditViewport(page, viewport, options, AxeBuilder, fail));
      await page.close();
    }
  } catch (error) {
    fail(error instanceof Error ? error.message : String(error));
  } finally {
    if (browser) await browser.close();
  }

  console.log(JSON.stringify({
    status: failures ? "AUTOMATED_FAIL" : "AUTOMATED_PASS",
    checks: reports,
    optionalAxe: AxeBuilder ? "EXECUTED" : "NOT_TESTED",
    wcagConformance: "MANUAL_REVIEW_REQUIRED",
  }, null, 2));
  if (!failures) {
    console.log("Automated rendered checks passed; they do not establish WCAG conformance.");
  }
  process.exitCode = failures ? 1 : 0;
}

main().catch((error) => {
  console.error(`ERROR: ${error.message}`);
  process.exitCode = 1;
});
