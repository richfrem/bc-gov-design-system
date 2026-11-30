# Retrofitting existing pages

1. **Baseline:** Run `python3 scripts/verify_bc.py --mode <mode> --target <path>` and save its diagnostics. Add `--full-page` for a complete page. Do not modify the target during this audit.
2. **Record structure:** Extract headings, labels and associated inputs, field names and IDs, table headers, and all links. Preserve IDs, names and verified destinations. Record unmapped links for review; do not guess replacements.
3. **Migrate incrementally:** Change one logical block at a time: header, content and forms, alerts and callouts, then footer. Preserve behavior and layout; compare each block with the baseline.
4. **Verify:** After each block, rerun the static check and, when a page can be rendered, `node scripts/verify_render.mjs --url <url>`. Compare structure, link targets and behavior with the baseline, and review the relevant acceptance checklist. Resolve applicable failures; document any remaining findings and checks that could not run. The scripts do not replace accessibility or visual review.
