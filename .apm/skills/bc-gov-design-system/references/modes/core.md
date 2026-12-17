# Core mode

## Purpose

Apply the official B.C. Design System to static HTML/CSS or a non-React
application that can consume CSS custom properties.

## Setup

1. Confirm the consumer has `@bcgov/design-tokens` and `@bcgov/bc-sans`.
2. Resolve `design-tokens-css`, `bc-sans-css`, and the consumer's existing
   `AGENTS.md` with the source resolver.
3. Import the package CSS in the host's documented asset pipeline. Do not copy
   token files or fonts into this skill or another repository.
4. Use official Storybook/component CSS as a pattern reference.

## Implementation

- Use official semantic token names exactly.
- Use BC Sans from the installed package.
- Keep host layout and framework concerns separate from token/component behavior.
- Use semantic HTML, visible keyboard focus, associated labels/errors, meaningful
  status, and responsive layout.
- If a React project can use the official components, route to React mode.

## Retrofit

Use [the retrofit workflow](../retrofit-workflow.md). Preserve IDs, routes,
behavior, and public-service content. Do not silently replace missing facts.

## Validate

Run `verify_bc.py --mode core`. Then check desktop/mobile rendering, keyboard
operation, focus, WCAG 2.2 AA, Grade 8 content, and visual fidelity. Complete
[the HTML checklist](../acceptance-criteria/html.md).
