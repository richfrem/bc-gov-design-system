# React reference migration

This file no longer duplicates the component catalogue.

Use, in order:

1. `node_modules/@bcgov/design-system-react-components/AGENTS.md`
2. `node_modules/@bcgov/design-system-react-components/dist/index.d.ts`
3. Official Storybook MDX in the active official checkout, or official Storybook
4. `node_modules/@bcgov/design-tokens/AGENTS.md`

`@bcgov/design-system-react-components` version 0.9.0 or later provides the
referenced agent instructions. A consumer may use an older component package for
application reasons, but this skill must warn that the authoritative agent
instructions and current types are unavailable.

See [React mode](modes/react.md) for the unique installation, SSR, composition,
testing, and retrofit workflow.
