# Persian typography profile

- Persian prose, headings, captions and tables: XB Niloofar (original four OFL faces bundled in assets/templates/math-education-template/fonts/). Use the bundled fonts or installed original family; no substitution without explicit permission.
- Explicit synthetic bold/slant for Regular-only font; disclose this in QA. Latin DejaVu Serif, code DejaVu Sans Mono; math symbols remain engine/class math fonts.
- For a new XeLaTeX/XePersian document, load `assets/persian-font-profile.tex` after xepersian. Do not silently override an existing mandated template.
- Check font name with `fc-match`, inspect actual PDF with `pdffonts`, extract with `pdftotext`, and render pages. A successful build alone is insufficient. Verify joined Persian letters, ZWNJ, Persian digits, mixed-direction formulas, tables and heading hierarchy.
- PDF extraction may reorder RTL text. Open the source and verify the visual page before citing.
- Markdown instruction files are plain text; the host UI controls their displayed font.

The profile enables XeTeX ActualText to improve Unicode mapping. Some PDF text extractors still reverse Persian word characters; visual page reading remains mandatory for heuristic hits.
