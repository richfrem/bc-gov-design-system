# Unofficial BC Government Design System agent skill

This is my personal project, not an official B.C. Government repository or product. I built it to make guidance from the B.C. Government Design System accessible to agentic coding tools as a reusable skill.

The skill lives at [`.apm/skills/bc-gov-design-system`](.apm/skills/bc-gov-design-system/). It packages and adapts design-system guidance—including tokens, BC Sans, component patterns and accessibility practices—as one [APM](https://github.com/microsoft/apm) skill with six modes: `core` (HTML/CSS), `react`, `blazor`, `pptx`, `sharepoint` and `oracle-forms`. It is independent of, and is not affiliated with or endorsed by, the Province of British Columbia.

**Currency:** based on the upstream B.C. Design System as of 2026-10-25: `@bcgov/design-system-react-components` 0.8.1, `@bcgov/design-tokens` 5.0.0 (upstream commit `020bd78`). See [upstream-sources.md](.apm/skills/bc-gov-design-system/references/upstream-sources.md) for sources and the refresh procedure.

## Layout

```
apm.yml                                  package manifest
.apm/skills/bc-gov-design-system/
  SKILL.md                               router (picks the mode)
  references/modes/{core,react,blazor,pptx,sharepoint,oracle-forms}.md
  references/                            component guidance, retrofit workflow and acceptance-criteria/
  assets/                                colors_and_type.css, BC Sans fonts, logo, generate.js, examples/ (UI kit, previews)
  scripts/                               static and optional browser verification
  tests/                                 static checker regression tests
  evals/evals.json                       trigger evals
```

All files are real files (no symlinks). Edit sources under `.apm/` and reinstall; never edit deployed copies in `.agents/`, `.claude/` or similar.

## Install

Full instructions (global, project-local, update, remove) are in [INSTALL.md](INSTALL.md); layout and design decisions are in [architecture.md](architecture.md); agent rules are in [AGENTS.md](AGENTS.md).

Requires APM 0.35.0 or newer (`apm --version`).

Global, for every project on the workstation. Clone the repository and install from the clone with its absolute path (relative paths such as `.` are rejected):

```powershell
# Windows (PowerShell), from the clone
apm install "$PWD" --global --target claude,copilot,codex,agy --parallel-downloads 0
```

```bash
# macOS / Linux, from the clone
apm install "$PWD" --global --target claude,copilot,codex,agy
```

Project-local: run `apm install <path-to-clone> --target claude,copilot,codex,agy` inside the project, and git-ignore the deployed folders (`.agents/`, `.claude/`, `.codex/`, `.github/agents/`, `apm_modules/`).

Verify the skill appears under `~/.agents/skills/bc-gov-design-system/` (global) or the project's harness folder.

## Use

```
Use the bc-gov-design-system skill to build a permit application form.
```

## Upstream

This personal project incorporates and adapts material from the [B.C. Government Design System](https://github.com/bcgov/design-system), maintained by the Province of British Columbia. The bundled generated design tokens are copied from upstream; the curated token aliases, component guidance, examples and supporting material adapt upstream material. The package does not require an upstream repository checkout to install; React-mode consumers install the referenced upstream React components and BC Sans packages in their own project.

## License and attribution

This repository's code is offered under the [Apache License 2.0](LICENSE). Upstream design-system content is subject to the [Creative Commons Attribution 4.0 International license](LICENSE_CONTENT); see the [upstream repository](https://github.com/bcgov/design-system) for its original material and notices. This package adapts upstream guidance and examples and retains the upstream generated token file. BC Sans is © Province of British Columbia; see the [bundled font license](.apm/skills/bc-gov-design-system/assets/fonts/LICENSE). Government logos and trademarks may be subject to separate restrictions. This is an independent personal project; it is not an official B.C. Government product, and no government affiliation or endorsement is implied.
