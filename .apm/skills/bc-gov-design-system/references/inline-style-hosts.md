# Applying official tokens in inline-only hosts

SharePoint text web parts and some CMS/email hosts cannot load `<style>` or
resolve CSS custom properties. Do not copy a checked-in palette into this skill.

## Deterministic transformation

1. Resolve `design-tokens-css` and the relevant official component CSS with
   `scripts/source_resolver.py`.
2. Record package versions and source paths in the change or generated report.
3. Parse the required `var(--token)` references from the official component CSS.
4. Resolve each variable from the authoritative token CSS.
5. Inline the resolved value into the host representation.
6. Preserve semantics, links, image placement, alt text, and host structure.
7. Repeat the transform on the output and prove it is idempotent.

If a token or component CSS is unavailable, stop and identify the missing
package/file. Do not substitute a remembered hex value.

## SharePoint boundary

Inline output is "BC design tokens applied", not "design-system compliant".
Re-run the transformation whenever the installed token or component version
changes. A hosted fragment cannot provide BC Sans, persistent headers, or a
site-wide footer by itself; those require separately approved host capabilities.

## Human review

Check text, links, status meaning, contrast, keyboard behavior, responsive
overflow, host sanitization, and the rendered result.
