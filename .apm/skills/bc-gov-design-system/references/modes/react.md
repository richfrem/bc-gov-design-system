# React mode

## Resolve authority

Require the installed consumer packages:

- `@bcgov/bc-sans`
- `@bcgov/design-tokens`
- `@bcgov/design-system-react-components`

Resolve and read each available package `AGENTS.md`, the current
`dist/index.d.ts`, and official Storybook/component source. Never infer props
from an earlier skill example.

Package AGENTS guidance is expected from design tokens 5.1.0 and React
components 0.9.0 or later. Older application dependencies remain possible, but
warn when the referenced instructions are unavailable and validate the
installed types instead.

## Install and entry points

Do not silently install dependencies. Once present:

- Import `@bcgov/bc-sans/css/BC_Sans.css` once.
- Use the package root for client-rendered component imports.
- For SSR, use `/ssr` and import
  `@bcgov/design-system-react-components/style.css` once in the root layout.
- Do not mix default and `/ssr` entries.

## Composition

- Prefer official components and their props.
- Use the shipped TypeScript declarations as the prop contract.
- Use `Form` and the components' validation/error APIs.
- Extend a missing pattern with React Aria primitives rather than ad hoc
  inaccessible controls.
- Do not override component internal class names or rely on undocumented props.
- Consult upstream Storybook for behaviour and examples.

## Verify

Run the static checker and the consumer's type/build/test commands. Add focused
interaction and accessibility tests for generated behavior. Review SSR
styling, keyboard focus, validation, and responsive layout. Complete
[the React checklist](../acceptance-criteria/react.md).

For SPFx, React mode owns component code; SharePoint mode owns host publishing
and text-web-part boundaries.
