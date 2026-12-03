# Acceptance criteria: Oracle Forms

Review each applicable item. Compiling proves the modules build, not that they look right; check the running form.

## Theme
- [ ] `bcds_theme_olb.xml` and `bcds_theme.pld` regenerated from the current `colors_and_type.css` (not edited by hand)
- [ ] `bcds_theme_mapping.md` shows every role at 4.5:1 or more
- [ ] The object library and PL/SQL library build and compile before the forms that use them

## Forms
- [ ] No hex or non-palette `rNNgNNbNN` values in any form, menu or object library XML
- [ ] Every canvas has an explicit palette background; no black canvas when running
- [ ] Items use `BCDS_PC_*` property classes or `BCDS_VA_*` visual attributes; `FontName` is `BC Sans`
- [ ] Pixel coordinates on the 8px grid; the window starts maximized
- [ ] Current record and current item are visibly marked
- [ ] Navy header band with the application name; acknowledgment footer text present
- [ ] Labels, prompts, titles, menus and messages in sentence case
- [ ] Errors are shown as text, not only by colour

## Client
- [ ] BC Sans installed on each client (`install_bc_sans_desktop.py --check`) and visible in the running form
- [ ] Keyboard-only use tested: every field and button reachable, current item visible
- [ ] Result reported as "BC design tokens applied to Oracle Forms", not "design-system compliant"
