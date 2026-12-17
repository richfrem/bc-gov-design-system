# Authoritative source resolution

## Official checkout

Given `--project-root`, the resolver searches that path and its ancestors for:

- `AGENTS.example.md`
- `packages/design-tokens/package.json`
- `packages/react-components/package.json`

It then resolves documented `packages/...` paths. It does not infer a source
from the installed skill location.

At the reviewed local clone:

- branch: `main`
- commit: `4c31788779010935ef0767dd4c80aeead75726ea`
- worktree: clean
- token source version: 5.1.0
- checked-in token `dist` version: 5.0.0
- React components version: 0.9.1

The version discrepancy is reported in resolver output. Do not silently choose
between source and generated distribution metadata.

## APM consumer

When not in an official checkout, the resolver searches the consumer root and
its ancestors for:

- `node_modules/@bcgov/design-tokens`
- `node_modules/@bcgov/design-system-react-components`
- `node_modules/@bcgov/bc-sans`

It verifies package files directly rather than assuming package `exports`
allows a package.json lookup.

## Minimum guidance versions

Official `AGENTS.example.md` says package `AGENTS.md` guidance is available in:

- `@bcgov/design-tokens` 5.1.0 or later
- `@bcgov/design-system-react-components` 0.9.0 or later

These are minima for the referenced instructions, not universal application
minimums. The React package peer currently requires `@bcgov/bc-sans ^2.1.0`.

## Missing sources

The resolver must name the missing package or path. Ask the user to install or
provide it. It must not clone a sibling repository, install dependencies, or
fall back to values copied into this skill.

## Refresh

When refreshing this skill:

1. Record official branch, commit, status, and package versions.
2. Run the resolver and its official/consumer fixtures.
3. Review upstream `AGENTS.example.md`, package-specific `AGENTS.md`, Storybook,
   types, package exports, licenses, and changelogs.
4. Update only procedures/adapters, tests, and migration evidence.
5. Re-run package, skill, static, generator, and render checks.
