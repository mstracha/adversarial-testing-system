# Design documentation

This directory contains the current design specification, internal design
history, and reproducible generated editions.

- `AdversarialTestingSystemDesign.md` is the comprehensive current ATS v1.0 design specification.
- `IntelligentAdversarialTestingDesign.md` is the internal historical v0.3
  proposed specification. It is excluded from the public source export.
- `diagrams/src/` contains editable Mermaid sources.
- `diagrams/rendered/` contains generated SVG figures.
- `exports/` contains browser and printable editions.
- `tools/` contains the documentation build scripts.

The versioned schemas, property catalog, and examples live at the repository root because they are implementation contracts rather than documentation-only assets.

## Rebuild

From this directory, with Node.js and npm installed:

```powershell
npm install
npm run diagrams
npm run html:v1
npm run pdf:v1
```

The default `npm run html` and `npm run pdf` commands build the current v1.0
edition. Explicit `html:historical` and `pdf:historical` commands rebuild the
internal historical edition for provenance review only.

Puppeteer supplies the default browser used for Mermaid and PDF generation. To use an installed browser instead, set `PUPPETEER_EXECUTABLE_PATH` before running the commands.

Markdown, Mermaid, schemas, catalogs, and examples are authoritative. HTML, PDF, and SVG files are generated artifacts and must be regenerated after a material source change.
