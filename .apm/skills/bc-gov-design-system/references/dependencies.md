# Runtime dependencies

The APM skill is Python/Node source only. It does not declare or install runtime
dependencies in the consumer project.

## Python

Minimum: Python 3.10.

The resolver, token compatibility generator, Oracle Forms generator, desktop
font adapter, and static verifier use only the Python standard library.

Optional:

| Tool | Used by | Behavior when missing |
|---|---|---|
| `markitdown` | `verify_bc.py --mode pptx` | Reports a warning; deck text needs manual inspection |

## Node.js

Minimum: a Node version compatible with the consumer package set. No Node
package is installed by this skill.

| Package | Used by | Requirement |
|---|---|---|
| `@bcgov/bc-sans` | every web mode | Consumer or approved explicit source |
| `@bcgov/design-tokens` | every token adapter | Consumer or official checkout |
| `@bcgov/design-system-react-components` | React mode | Consumer or official checkout |
| `pptxgenjs` | `generate_pptx.js` | Required only when generating PPTX |
| `sharp` | `generate_pptx.js` | Required only when an SVG logo must be rasterized |
| `playwright` | `verify_render.mjs` | Required for rendered checks |
| `@axe-core/playwright` | `verify_render.mjs` | Optional; warns when axe checks are unavailable |

## Other tools

- Oracle Forms 14c toolchain: required only to compile and test generated Forms
  artifacts.
- `fc-cache`: optional on Linux after per-user font installation.
- Approved font and logo assets: supplied by an installed package, official
  checkout, or explicit verified path; never bundled by this skill.

Scripts fail clearly and do not install missing dependencies.
