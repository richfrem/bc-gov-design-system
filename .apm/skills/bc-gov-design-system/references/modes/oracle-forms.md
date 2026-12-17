# Oracle Forms mode

Oracle Forms is a platform adapter for official B.C. Design System tokens. It
does not create an official Forms component library or prove platform
conformance.

## Generate

```bash
python scripts/generate_oracle_forms_theme.py \
  --project-root <consumer-root> \
  --out <build-folder> \
  [--base-size 10] \
  [--runtime-colours rgb255|palette]
```

The generator resolves the installed or official-checkout
`@bcgov/design-tokens` CSS, maps semantic roles to Oracle Forms visual
attributes/property classes, and emits:

- an object-library XML file
- PL/SQL runtime helpers
- a palette and contrast mapping report with provenance

No authoritative token value is maintained in the script. `--css <path>` is an
explicit migration escape hatch for an approved source.

## Font

Resolve `@bcgov/bc-sans`; prefer installed TTF/OTF files. Use
`scripts/install_bc_sans_desktop.py --out <dir>` to check or convert approved
sources, or `--install` only after explicit user approval. See
[desktop fonts](../desktop-fonts.md).

## Limits

Forms palette matching is an adapter behavior. Review the generated contrast
report, keyboard behavior, Java-client screen-reader behavior, runtime colour
behavior, zoom/scaling, and visible-current-item strategy in the target Forms
version. Building/compiling Forms modules belongs to the consumer toolchain.

## Integration

Keep generated files in the consumer build area. Build providers before forms,
attach the PL/SQL library, subclass generated property classes, and regenerate
after the installed token package changes. Report "BC design tokens applied to
Oracle Forms", not "design-system compliant".

Complete [the Oracle Forms checklist](../acceptance-criteria/oracle-forms.md).
