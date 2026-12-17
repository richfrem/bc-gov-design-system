---
name: applying-bc-design-system
description: Applies and validates the B.C. Design System from authoritative official
  or installed @bcgov sources for React, HTML, Blazor, SharePoint, PowerPoint, and
  Oracle Forms. Use for BC Gov UI, tokens, BC Sans, accessibility, retrofit, or
  @bcgov packages. Not for non-B.C.-government or generic UI.
user-invocable: true
allowed-tools: Bash, Read, Write
---

# B.C. Government Design System

The official `bcgov/design-system` repository and installed `@bcgov/*` packages
own design-system facts. This skill owns implementation, generation, validation,
and retrofit workflows.

## Contents

[Quick start](#quick-start) • [Modes](#modes) • [Constraints](#constraints) •
[Workflow](#workflow) • [Verification](#verification) • [References](#references)

## Quick start

1. Follow the consuming repository's existing `AGENTS.md`; discover official
   `AGENTS.example.md` and installed package-specific `AGENTS.md`.
2. Run `source_resolver.py` with the consumer as `--project-root`.
3. Read the selected mode. Missing packages must be reported, not installed
   silently and not replaced with copied values.

## Modes

| Mode | Read |
|---|---|
| core | [core](references/modes/core.md) |
| react | [react](references/modes/react.md) |
| blazor | [blazor](references/modes/blazor.md) |
| sharepoint | [SharePoint](references/modes/sharepoint.md) |
| oracle-forms | [Oracle Forms](references/modes/oracle-forms.md) |
| pptx | [PowerPoint](references/modes/pptx.md) |

Ask if the target is ambiguous; default plain web work to `core`.

## Constraints

- Resolve tokens from `@bcgov/design-tokens`, fonts from `@bcgov/bc-sans`, and
  React APIs from installed declarations and Storybook.
- Use official agent instructions; never copy or override them.
- Use WCAG 2.2 Level AA, Grade 8/Flesch-Kincaid, and human review.
- Preserve behavior and ask about missing service facts.
- Label transformed inline output "BC design tokens applied", never compliant.

## Workflow

1. Resolve authoritative resources and record provenance.
2. Read consumer instructions and the selected mode.
3. Prefer official components; use host adapters only where supported.
4. Build from official token names or generated resolved output.
5. Retrofit incrementally and verify against the baseline.

## Verification

```bash
python scripts/source_resolver.py --project-root <consumer-root>
python scripts/verify_bc.py --mode <mode> --project-root <consumer-root> --target <path>
```

Complete the relevant checklist: [HTML](references/acceptance-criteria/html.md),
[React](references/acceptance-criteria/react.md),
[Blazor](references/acceptance-criteria/blazor.md),
[SharePoint](references/acceptance-criteria/sharepoint.md),
[PowerPoint](references/acceptance-criteria/pptx.md), or
[Oracle Forms](references/acceptance-criteria/oracle-forms.md).

## References

[Sources](references/upstream-sources.md) • [Dependencies](references/dependencies.md) •
[Desktop fonts](references/desktop-fonts.md) •
[PowerPoint validation](references/powerpoint-validation.md) •
[Inline hosts](references/inline-style-hosts.md) • [Retrofit](references/retrofit-workflow.md) •
[Reconciliation](references/reconciliation-report.md)
