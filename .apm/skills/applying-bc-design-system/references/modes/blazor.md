# Blazor mode

There is no official B.C. Blazor component package. Build a host adapter from
the official tokens, font package, and documented Storybook patterns.

## Setup

1. Resolve `@bcgov/design-tokens` and `@bcgov/bc-sans`.
2. Publish or otherwise serve the package assets through the application's
   approved static-asset pipeline.
3. Use the official CSS custom properties; if the host cannot retain package
   CSS, generate compatibility or resolved output and record provenance.
4. Import BC Sans from the package's approved web format.

## Adapter

- Keep Razor behavior and scoped CSS in the consuming Blazor project.
- Translate official component roles and states without claiming that they are
  official Blazor components.
- Use native semantic controls and preserve Blazor validation events.
- Provide labels, descriptions, `aria-invalid`, `aria-describedby`, live status,
  keyboard behavior, and visible focus.
- Reference official token names directly or generate `--color-*` aliases with
  `scripts/generate_compatibility_tokens.py` for legacy consumers.

## Verify

Run `verify_bc.py --mode blazor`, the consumer's .NET build/tests, and rendered
browser checks. Exercise keyboard, validation, state transitions, and scoped
CSS. Complete [the Blazor checklist](../acceptance-criteria/blazor.md).
