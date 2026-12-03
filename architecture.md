# Architecture Overview

This repository packages the official **B.C. Government Design System** (tokens v5, components v0.8, BC Sans, WCAG 2.1 AA rules) as **one APM skill**, `bc-gov-design-system`, with six modes. There is no plugin wrapper: primitives live in `.apm/skills/` at the repository root, the skill is self-contained, and nothing is symlinked.

## 1. Directory structure

```text
claude-design-bc-gov-design-system/
├── apm.yml                                   # APM package manifest (v2.0.0)
├── .apm/skills/bc-gov-design-system/
│   ├── SKILL.md                              # Router: picks the mode
│   ├── references/
│   │   ├── modes/                            # core, react, blazor, pptx, sharepoint, oracle-forms playbooks
│   │   ├── core-reference.md                 # Full token and component patterns
│   │   ├── react-reference.md                # React component patterns
│   │   ├── inline-style-hosts.md             # Hosts that strip <style> (SharePoint, CMS, email)
│   │   ├── brand-foundations.md              # Voice, layout, state and motion rules
│   │   ├── retrofit-workflow.md              # Incremental migration and verification
│   │   └── acceptance-criteria/              # html, react, blazor, pptx, sharepoint, oracle-forms checklists
│   ├── assets/                               # colors_and_type.css, BC Sans fonts, logo, generate.js, examples/ (UI kit, previews)
│   ├── scripts/                              # verify_bc.py and optional verify_render.mjs
│   ├── tests/                                # test_verify_bc.py regression tests
│   └── evals/evals.json                      # Trigger evals (root array, should_trigger)
├── README.md
├── INSTALL.md                                # Global and project-local APM install
├── architecture.md                           # This overview
├── AGENTS.md / CLAUDE.md                     # Agent rules (CLAUDE.md bridges to AGENTS.md)
```

## 2. Modes

| Mode | Target | Playbook |
|---|---|---|
| `core` | Static HTML/CSS, tokens, headers, footers, forms, alerts | `references/modes/core.md` |
| `react` | React / Next.js with `@bcgov/design-system-react-components` | `references/modes/react.md` |
| `blazor` | Blazor Server or WASM, Razor | `references/modes/blazor.md` |
| `pptx` | PowerPoint decks via `assets/generate.js` | `references/modes/pptx.md` |
| `sharepoint` | SharePoint Online pages, text web parts, static HTML in libraries, shared assets | `references/modes/sharepoint.md` |
| `oracle-forms` | Oracle Forms 14c: object library and PL/SQL theme generated from the tokens (`scripts/generate_oracle_forms_theme.py`), Forms palette mapping, BC Sans for desktop clients (`scripts/install_bc_sans_desktop.py`) | `references/modes/oracle-forms.md` |

```mermaid
flowchart LR
    U[User request] --> R[SKILL.md router]
    R -->|HTML/CSS| C[core]
    R -->|React| X[react]
    R -->|Blazor| B[blazor]
    R -->|Deck| P[pptx]
    R -->|SharePoint| S[sharepoint]
    R -->|Oracle Forms| OF[oracle-forms]
    C & B & P --> CR[core-reference.md]
    X --> RR[react-reference.md]
    S --> IH[inline-style-hosts.md]
    C & X & B & P & S --> A[assets/ tokens, fonts, logo]
```

## 3. Design decisions

- **One skill, modes in references.** The four former skills (core, react, blazor, pptx) became mode playbooks, plus a new `sharepoint` mode; their content was preserved. The router stays under 100 lines.
- **Self-contained.** Fonts and logo are real files inside `assets/`; `colors_and_type.css` is the canonical token file.
- **APM-native.** Install with `apm install`; see [INSTALL.md](INSTALL.md). Deployed copies in `.agents/`, `.claude/` and similar are generated and git-ignored.
- **Project-specific rules stay out.** Consumer repositories (for example `jag-csb-intranet`) own their division headers, link maps and publish commands.

## 4. Verification

```bash
python3 <path-to-packaging-with-apm>/scripts/validate_apm_package.py --path .
python3 <path-to-authoring-skills>/scripts/audit_skill.py .apm/skills/bc-gov-design-system --mode source
```

Review each mode against `references/acceptance-criteria/<mode>.md` (`html.md` for `core`). Run `scripts/verify_bc.py` and, when Playwright is available, `scripts/verify_render.mjs`; run the static checker regression tests with `python3 -m unittest discover -s .apm/skills/bc-gov-design-system/tests`.
