# Unofficial BC Government Design System agent skill

This is my personal project, not an official B.C. Government repository or product. I built it to make guidance from the B.C. Government Design System accessible to agentic coding tools as a reusable skill.

The skill lives at [`.apm/skills/applying-bc-design-system`](.apm/skills/applying-bc-design-system/). It is an [APM](https://github.com/microsoft/apm) adapter with six modes: `core`, `react`, `blazor`, `pptx`, `sharepoint`, and `oracle-forms`. The official `bcgov/design-system` repository and installed `@bcgov/*` packages own tokens, fonts, components, documentation, visual assets, and requirements; this skill owns source resolution, implementation workflows, generators, checks, and retrofit procedures. It is independent of, and is not affiliated with or endorsed by, the Province of British Columbia.

**Evidence:** reviewed the clean local official clone at commit `4c31788779010935ef0767dd4c80aeead75726ea` on `main`. It reports token source 5.1.0, token `dist` metadata 5.0.0, and React components 0.9.1. The resolver reports this discrepancy instead of choosing silently. See [upstream-sources.md](.apm/skills/applying-bc-design-system/references/upstream-sources.md).

## Layout

```
apm.yml                                  package manifest
.apm/skills/applying-bc-design-system/
  SKILL.md                               router (picks the mode)
  references/modes/{core,react,blazor,pptx,sharepoint,oracle-forms}.md
  references/                            component guidance, retrofit workflow and acceptance-criteria/
  scripts/                               source resolution, generators, installers and verification
  tests/                                 resolver, verifier, generator and ownership-safety tests
  evals/evals.json                       trigger evals
```

All files are real files (no symlinks). Upstream tokens, fonts, components, documentation, examples, and approved visual assets are not duplicated here.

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

Verify the skill appears under `~/.agents/skills/applying-bc-design-system/` (global) or the project's harness folder.

## Use

```
Use the applying-bc-design-system skill to build a permit application form.
```

## Upstream

This personal project references workflows from the [B.C. Government Design System](https://github.com/bcgov/design-system), maintained by the Province of British Columbia. It does not maintain a second token, font, component, or documentation set. Consumer projects install official packages; an official-repository development workflow resolves source directly. The full evidence and replacement inventory is in [the reconciliation report](.apm/skills/applying-bc-design-system/references/reconciliation-report.md).

## License and attribution

This repository's skill source is offered under the [Apache License 2.0](LICENSE). Upstream content remains governed by its upstream licenses and notices; see the [official repository](https://github.com/bcgov/design-system). BC Sans licenses, package terms, logos, and trademarks are resolved from authoritative sources and are not redistributed by this skill. This is an independent personal project; it is not an official B.C. Government product, and no government affiliation or endorsement is implied.
