# PowerPoint mode

## Generate

Install `pptxgenjs` in the consuming project, resolve `@bcgov/design-tokens`,
and run:

```bash
node scripts/generate_pptx.js \
  --project-root <consumer-root> \
  --logo <approved-logo-path> \
  --output <deck.pptx>
```

In an official checkout, the generator can resolve the checked-in approved SVG.
In a separately installed consumer, pass an approved logo path; the skill does
not ship or synthesize government visual assets.

The generator reads token values at runtime and uses BC Sans. Verify BC Sans is
installed on the machine that opens the deck. If a different presentation
processor is required, request an explicit fallback rather than silently
substituting a font.

## Content

Keep placeholders only in templates. Replace service names, ministry, dates,
facts, contacts, and legal statements from verified user input. Use sentence
case, Grade 8 language, descriptive links, and human review.

## QA

Run static checks, open/render the deck, extract text with `markitdown`, verify
reading order, alt text, table content, contrast, font availability, and
slide-level layout. Complete [the PowerPoint checklist](../acceptance-criteria/pptx.md).
