# Core implementation workflow

This replaces the former copied token and component catalogue. The official
design system owns exact values, APIs, and component styling.

## Resolve

Run the source resolver for the consuming project. For CSS-capable applications,
import the path reported for `@bcgov/design-tokens/css/variables.css` and
`@bcgov/bc-sans/css/BC_Sans.css`. Verify package files before writing an import.

## Compose

1. Use semantic HTML and the closest documented official component pattern.
2. Use the installed token names exactly. Do not guess, abbreviate, override, or
   hardcode them.
3. For a non-React pattern, inspect the active Storybook MDX and component CSS.
   Reproduce behavior and accessible semantics, not the React implementation API.
4. Use official React components when a React application is supported.
5. Keep page grid and major layout in normal CSS/grid/flexbox; upstream has no
   token category for page-level layout.
6. Ask for human decisions when requirements, service facts, destinations, or
   content are missing.

## Component workflow

- Locate an official Storybook/component source for the intended role.
- Record component, version, props/types or source path, and relevant tokens.
- Implement only the host adaptation and its tests.
- Do not create a custom component when the official React library covers it.
- For unsupported hosts, label the result as design tokens applied; do not claim
  a design-system-compliant component.

## Forms

Preserve programmatic labels, hints, errors, autocomplete, validation, keyboard
order, and focus. Use native form semantics or the official React form API.
Do not invent eligibility, evidence, fees, deadlines, or processing facts.

## Generated representations

Use `scripts/generate_compatibility_tokens.py` only for legacy `--color-*`
consumers. For non-CSS hosts, resolve values through
`scripts/source_resolver.py`, write a provenance record, and regenerate after
package changes.

## Review

Run `verify_bc.py`, render at desktop and mobile widths, review keyboard/focus
behavior, test WCAG 2.2 AA, check Grade 8/Flesch-Kincaid content, and complete a
human visual and content review.
