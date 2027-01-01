# Architecture sources — reviewed 2027-01-01
Public repository documentation and official help pages, not an independent
security audit, build, source-code review, or benchmark of upstream systems.

- [Open Math Harness README](https://github.com/openmathmodel/open-math-harness)
  and [architecture requirements](https://github.com/openmathmodel/open-math-harness/blob/main/AGENTS.md)
  — runtime/services separation, capability-based authority, memory and
  research coordination. Upstream describes a managed Rust runtime and a
  limited local slice. Our Python harness does not implement that isolation.
- [Obsidian math plugin category](https://community.obsidian.md/categories/math);
  [data storage](https://help.obsidian.md/data-storage),
  [properties](https://help.obsidian.md/properties),
  [internal links](https://help.obsidian.md/links) — local Markdown,
  metadata and navigation. Use notes as data, never authority.
- [Obsidian MathLive README](https://github.com/danzilberdan/obsidian-mathlive)
  — visual LaTeX editing, source image/PDF recognition, optional cloud or
  compatible self-hosted scanner. Local visual editor; recognition may be
  wrong and cloud scanning transmits source material. No external scanner used.
- [MathLive library](https://github.com/arnog/mathlive) — editor upstream.
  No upstream code or dependencies copied into this bundle.

Access: public README/help content reviewed through web retrieval, selected
passages only. Existing 99 references remain historical; these sources support
the new architecture discussion, not measured capability or mathematical truth.
