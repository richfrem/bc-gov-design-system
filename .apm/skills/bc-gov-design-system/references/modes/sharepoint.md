# SharePoint mode

## Choose the route

| Target | Route |
|---|---|
| Modern text web part | Resolve and inline values with [inline hosts](../inline-style-hosts.md) |
| Static HTML in a library | Generate/import official package assets through approved publishing |
| SPFx customizer or web part | Use React mode for code plus SharePoint publishing rules |

## Modern text web part

Sanitizers may remove links to stylesheets, `<style>`, custom fonts, and CSS
variables. Transform official tokens into inline values, retain structure, and
prove the transform is idempotent. Record token package/version provenance.
Do not promise site chrome, loaded BC Sans, or a footer from a fragment alone.

## Static HTML

Use approved site-level asset locations for package-derived tokens and fonts.
Verify identity, permissions, MIME type, CORS, URL, licensing, and browser
loading. Do not upload this APM skill recursively or publish a copied token
bundle.

## SPFx

Install the official React dependencies in the SPFx project and follow React
mode. Keep tenant, division, navigation, URL, and publishing rules in the
consumer repository.

## Link and content safety

Preserve alt text, targets, table structure, IDs, and verified destinations.
Map only known links; report unresolved mappings. Follow host-specific external
and download-link policy. No project-specific SharePoint publishing commands
belong in this skill.

Complete [the SharePoint checklist](../acceptance-criteria/sharepoint.md).
