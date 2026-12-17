# Upstream-contribution reconciliation report

## Contents

- [Scope and evidence](#scope-and-evidence)
- [Inventory disposition](#inventory-disposition)
- [Removed content and replacements](#removed-content-and-replacements)
- [Retained unique capabilities](#retained-unique-capabilities)
- [AGENTS reconciliation](#agents-reconciliation)
- [Portability](#portability)
- [Migration and compatibility](#migration-and-compatibility)
- [Tests and known limits](#tests-and-known-limits)

## Scope and evidence

This refactor reviewed every file in the former 58-file skill, including
references, modes, acceptance criteria, 30 duplicated assets/examples, scripts,
tests, and evaluations. The local official clone was inspected read-only at:

- repository: `bcgov/design-system`
- branch: `main`
- commit: `4c31788779010935ef0767dd4c80aeead75726ea`
- worktree: clean
- token source version: 5.1.0
- checked-in token `dist` version: 5.0.0
- React components version: 0.9.1

The checked-in token manifest discrepancy is intentionally reported by the
resolver and requires no assumption or silent refresh.

## Inventory disposition

| Former area | Disposition | Evidence and replacement |
|---|---|---|
| `SKILL.md` | REFACTOR | Retains six modes; routes authoritative sources and checks |
| Former copied token CSS | REMOVE / REFERENCE_UPSTREAM | Resolves installed or official `css/variables.css` |
| Former curated token-alias CSS | REMOVE / GENERATED COMPATIBILITY | `generate_compatibility_tokens.py` emits `var()` aliases only |
| `assets/fonts/*` | REMOVE / REFERENCE_UPSTREAM | Resolver finds `@bcgov/bc-sans`; desktop adapter accepts package or explicit verified paths |
| Former bundled PNG logo | REMOVE / REFERENCE_UPSTREAM | React package/official checkout or explicit approved path |
| `assets/examples/*` | REMOVE | Duplicated upstream-like examples, raw values, and stale behavior; Storybook/component source is authoritative |
| Former asset-directory PPT generator | REFACTOR / MOVE | `scripts/generate_pptx.js` resolves runtime tokens and approved logo |
| `core-reference.md` | REFACTOR | Procedure only; exact token/component values removed |
| `react-reference.md` | REFERENCE_UPSTREAM | Package `AGENTS.md`, declarations, and Storybook are authoritative |
| `brand-foundations.md` | REFACTOR | Retains plain-language, WCAG 2.2, HITL, and visual process; values removed |
| `modes/*` | REFACTOR | All six modes retained as host adapters |
| `inline-style-hosts.md` | REFACTOR | Deterministic resolve/inline/provenance workflow |
| `desktop-fonts.md` and installer | REFACTOR | Corrects OFL evidence and ownership-safe uninstall |
| Oracle generator | REFACTOR | Resolves official token names; no copied values |
| static/render verifier | REFACTOR | Six static modes, authoritative source check, WCAG 2.2 render tags |
| acceptance criteria | REFACTOR | Matches official AGENTS, source resolution, and human review |
| evals | KEEP / REDUCE THEN EXTEND | Retains routing cases; adds source/migration cases |
| tests | KEEP / EXPAND | Covers resolver, verifier, generators, and ownership safety |

## Removed content and replacements

| Removed content | Replacement source/function |
|---|---|
| Generated upstream token copy | `@bcgov/design-tokens/css/variables.css` |
| Manual alias values | `generate_compatibility_tokens.py` from official CSS |
| BC Sans binaries and Apache notice | `@bcgov/bc-sans` files/license or explicit approved source; SIL OFL 1.1 evidence retained in the report |
| PNG wordmark | Official React component asset/official SVG or approved explicit path |
| React prop catalogue | Installed `dist/index.d.ts`, package `AGENTS.md`, Storybook |
| Static component gallery | Official Storybook/component source; unique adapter procedures remain |
| Hardcoded PPT token map | Runtime source resolver |
| Hardcoded Oracle semantic values | Official token semantic mapping |

## Retained unique capabilities

- all six technology modes
- official-checkout and installed-package source resolution
- generated legacy compatibility aliases
- Oracle Forms XML/PLSQL/palette/contrast generator
- explicit and reversible desktop-font installation workflow
- PowerPoint generation workflow
- static and rendered verification
- incremental retrofit procedure
- host-specific SharePoint and Blazor adaptation
- trigger/routing evaluations and source/migration tests

## AGENTS reconciliation

The skill does not copy or override `AGENTS.example.md`. It directs consumers to
their existing `AGENTS.md` and installed package-specific instructions. It now
includes WCAG 2.2 Level AA, Grade 8/Flesch-Kincaid, Figma MCP guidance, human
clarification, content-design guidance, and no-invented-service-facts
requirements. Previous WCAG 2.1 baselines and hardcoded package API advice were
removed.

## Portability

- Official checkout: detected by repository structure from `--project-root`.
- APM consumer: package roots resolved from ancestor `node_modules`.
- No sibling repository, installed skill location, or APM deployment path is
  assumed.
- Missing package/path errors include the required capability; no silent
  installation or stale fallback is allowed.

## Migration and compatibility

Version 3 is a breaking cleanup because old asset paths are removed. The
compatibility generator supports temporary `--color-*` aliases. They are
generated `var()` references, not hand-maintained values. Consumers should
migrate to official token names and remove generated aliases after inventory.

## Tests and known limits

Automated evidence:

- resolver fixtures for official checkout and consumer `node_modules`
- missing-source failure behavior
- static verifier mode and literal-colour regressions
- generated compatibility alias checks
- Oracle Forms artifact/provenance generation
- BC Sans explicit TTF/OTF handling and uninstall ownership manifest
- coding-convention audit
- Python/JavaScript syntax checks
- APM skill audit

Not automatically proven:

- installation on every supported operating system
- Oracle Forms compilation/rendering in every target environment
- visual accessibility or government product conformance
- a live consumer npm installation for every package manager

These remain explicit human/toolchain checks, not success-shaped fallbacks.
