# PowerPoint validation evidence

## Test matrix

Validation was run against `pptxgenjs` in an ignored temporary dependency
directory and the local official clone at
`4c31788779010935ef0767dd4c80aeead75726ea`.

| Check | Result | Evidence |
|---|---|---|
| Official checkout token resolution | PASS | Resolver reported 5.1.0 source and 5.0.0 checked-in dist |
| Official auto-resolved logo | PASS with explicit stale-build approval | `--allow-stale-build` required for the observed mismatch |
| APM-style consumer with explicit logo | PASS | Installed package fixture and explicit approved SVG |
| SVG-to-PNG rasterization | PASS | `sharp` produced 848×327 PNG logo media |
| ZIP integrity | PASS | `ZipFile.testzip()` returned no corrupt entry |
| Slide count | PASS | 8 expected reference slides |
| Logo references | PASS | 3 picture relationships, no missing target |
| Aspect ratio | PASS | All logo pictures preserved approximately 2.5938:1 |
| Slide boundaries | PASS | No shape exceeded the slide canvas |
| Fictional-data marking | PASS | 9 visible example/fictional markers present |
| Text extraction | PARTIAL | `markitdown` execution is consumer/tool dependent; verifier reports final placeholders |
| Visual rendering | NOT_TESTED | No supported PowerPoint/LibreOffice renderer was available |
| Reading order and colour contrast | MANUAL_REVIEW_REQUIRED | Inspect the rendered deck and source data |
| Accessibility metadata | PARTIAL | Image description and text presence are checked; PowerPoint-specific semantics need human review |

## PNG compatibility finding

Direct SVG paths create an SVG relationship and an invalid Node-side `.png`
fallback in the tested `pptxgenjs` version. The generator now converts SVG to a
real PNG with `sharp`. If `sharp` is unavailable, generation fails with an
explicit instruction to install it or provide an approved PNG.

## Final-output behavior

The example deck intentionally contains visible fictional/test data. The static
verifier reports that content as a failure candidate so it cannot silently pass
as a real government briefing. Replace and verify all data before publication.
