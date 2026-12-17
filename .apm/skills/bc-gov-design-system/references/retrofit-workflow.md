# Retrofit workflow

1. **Resolve and baseline:** Run the source resolver for the consumer project.
   Run `verify_bc.py` from the installed skill with `--project-root` and
   `--mode`; save diagnostics without changing the target.
2. **Inventory:** Record routes, headings, labels, IDs, form behavior, table
   structure, links, assets, and package versions. Record unresolved
   destinations/facts for review; do not guess.
3. **Change one block:** Header, navigation, content/forms, status/callouts, then
   footer. Preserve behavior while replacing local values with resolved
   official assets/tokens.
4. **Differential check:** Rerun static checks and compare structure, links,
   behavior, and keyboard order against the baseline.
5. **Render:** Run `verify_render.mjs` when Playwright is available. Check
   desktop/mobile, WCAG 2.2 AA mechanics, focus, overflow, fonts, and host rules.
6. **Human review:** Review visual fidelity, content accuracy, Grade 8 language,
   service facts, Indigenous content, and accessibility. Record limitations.
