# Architecture overview

This APM package contains one skill. The skill owns implementation procedures,
adapters, source resolution, generators, and checks. The official B.C. Design
System owns authoritative tokens, fonts, React components, documentation,
accessibility/content requirements, and approved visual assets.

## Structure

```text
.apm/skills/applying-bc-design-system/
├── SKILL.md
├── references/
│   ├── modes/
│   ├── acceptance-criteria/
│   ├── upstream-sources.md
│   ├── dependencies.md
│   └── reconciliation-report.md
├── scripts/
│   ├── source_resolver.py
│   ├── generate_compatibility_tokens.py
│   ├── generate_oracle_forms_theme.py
│   ├── generate_pptx.js
│   ├── install_bc_sans_desktop.py
│   ├── verify_bc.py
│   └── verify_render.mjs
├── tests/
└── evals/evals.json
```

## Source resolution

`source_resolver.py` detects the official repository by structure and resolves
its source artifacts. Otherwise it resolves installed `@bcgov/*` packages from
the consumer's ancestor `node_modules`. It reports paths, versions, environment,
and warnings. Missing requirements fail clearly without installing packages or
falling back to copied values.

## Data flow

```mermaid
flowchart LR
  P[Consumer project] --> R[source_resolver.py]
  O[Official checkout] --> R
  R --> T[Installed official tokens]
  R --> F[Installed official fonts]
  R --> C[Official React types/AGENTS/Storybook]
  T --> OF[Oracle Forms generator]
  T --> PT[PowerPoint generator]
  T --> CA[Generated compatibility aliases]
  T --> V[Static/render verification]
```

## Boundaries

- The official design system defines WHAT to use.
- The skill defines HOW to apply, adapt, generate, test, and retrofit.
- React mode treats package `AGENTS.md`, declarations, and Storybook as authoritative.
- Blazor, SharePoint, PowerPoint, and Oracle Forms are host adapters, not official component packages.
- Consumer instructions, publishing rules, service facts, and decisions remain in the consumer repository.
- APM installation paths do not influence authoritative source discovery.

## Compatibility

Old `--color-*` names are not maintained as a token source. A migration file can be generated with `var()` references to official token names. Old reference paths remain as migration pointers where practical.
