# Research basis and source register

**Last full review:** ۱۸ آذر ۱۴۰۵ (9 December 2026)  
**Targeted repository verification:** ۱۹ آذر ۱۴۰۵ (10 December 2026)

This register documents the sources used to design the three-stage LaTeX workflow and the accompanying guide. Repository and website descriptions are snapshots of their public documentation on the access date; they are not security audits or guarantees of long-term maintenance.

## 1. Books

- Leslie Lamport, *LaTeX: A Document Preparation System: User's Guide and Reference Manual*, 2nd ed., Addison-Wesley, 1994. Official record: https://latex-project.org/help/books/
- Frank Mittelbach with Ulrike Fischer, *The LaTeX Companion*, 3rd ed., Addison-Wesley Professional, published 25 July 2025 (3 Mordad 1404). Official record: https://latex-project.org/help/books/
- Stefan Kottwitz, *LaTeX Beginner's Guide*, 3rd ed., Packt Publishing, published 27 February 2026 (8 Esfand 1404). Publisher page: https://www.packtpub.com/en-de/product/latex-beginners-guide-9781805804574

## 2. Peer-reviewed research and conference papers

- Sahil Kale and Vijaykant Nadadur, “TeXpert: A Multi-Level Benchmark for Evaluating LaTeX Code Generation by LLMs,” *Proceedings of the Fifth Workshop on Scholarly Document Processing (SDP 2025)*, pp. 7–16. DOI: https://doi.org/10.18653/v1/2025.sdp-1.2
- Jiawen Lyn and Yvette Graham, “TransLaTeX: Exposing the Last-Mile Execution Gap in LLM-Agent for Scientific Formatting,” *Proceedings of SciProdLLM*, pp. 19–24, 2025. DOI: https://doi.org/10.18653/v1/2025.sciprodllm-1.3
- Chunhong Yuan, Tianshi Wei, Chuangqi Li, Xing Yi, Shengrui Liu, Zixin Zhang, Yule Cai, and Xinke Du, “PaperOrchestrator: An LLM-Orchestrated Multi-Agent Pipeline for Automated End-to-End Scientific Paper Writing,” *Journal of King Saud University Computer and Information Sciences*, vol. 38, article 296, 2026. DOI: https://doi.org/10.1007/s44443-026-00708-4
- Junyi Hou, Andre Lin Huikai, Nuo Chen, Yiwei Gong, and Bingsheng He, “PaperDebugger: A Plugin-Based Multi-Agent System for In-Editor Academic Writing, Review, and Editing,” *Companion Proceedings of the ACM Web Conference 2026*, pp. 144–147. DOI: https://doi.org/10.1145/3774905.3793122

## 3. Educational tutorials, course notes, and package manuals

- Tobias Oetiker, Hubert Partl, Irene Hyna, and Elisabeth Schlegl, *The Not So Short Introduction to LaTeX2e*, version 6.4, 9 March 2021. CTAN package record: https://ctan.org/pkg/lshort-english; PDF: https://tug.ctan.org/info/lshort/english/lshort.pdf. This is a classic introductory tutorial; newer commands must be checked against current package documentation.
- The LaTeX Project, *Learn LaTeX in 16 Easy Lessons*: https://www.learnlatex.org/
- Vafa Khalighi, *XePersian*, CTAN package version 26.01.01, released 1 January 2026. CTAN describes support for both XeTeX and LuaTeX. The local TeX installation used for this build has the older 25.2.2 release (2025/02/02): https://ctan.org/pkg/xepersian
- Overleaf, *Learn LaTeX*: https://www.overleaf.com/learn/latex/
- Stefan Kottwitz, *LaTeX Beginner's Guide*, 3rd ed., Chapter 16, “Exploring Technology: From Engines to AI,” including “Using artificial intelligence”: https://subscription.packtpub.com/book/business-and-other/9781805804574/16/ch16lvl1sec16/exploring-technology-from-engines-to-ai

No private or user-uploaded university handout was present in the working context for this revision. Therefore, no private lecture note is claimed as a source; the section uses publicly accessible tutorials and package manuals.

## 4. Official websites and package documentation

- The LaTeX Project, Core Documentation: https://www.latex-project.org/help/documentation/
- Mermaid, Mindmap Syntax Documentation (experimental diagram syntax): https://mermaid.js.org/syntax/mindmap.html
- Overleaf, AI Features: https://www.overleaf.com/about/ai-features
- Agent Skills specification and repository: https://github.com/agentskills/agentskills
- GitHub Copilot customization documentation: https://docs.github.com/en/copilot/reference/customization-cheat-sheet
- CTAN `latexmk`: version 4.90, released 25 November 2026; https://ctan.org/pkg/latexmk
- CTAN `chktex`: https://ctan.org/pkg/chktex
- CTAN `latexindent`: https://ctan.org/pkg/latexindent
- CTAN `booktabs`: https://ctan.org/pkg/booktabs
- CTAN `siunitx`: https://ctan.org/pkg/siunitx
- CTAN `xepersian`: version 26.01.01; supports XeTeX and LuaTeX, so the package name alone is not a safe engine discriminator: https://ctan.org/pkg/xepersian

## 5. GitHub projects reviewed

- ColTex: https://github.com/coltexeditor/coltex
- LatentDraft: https://github.com/tchauffi/LatentDraft
- Refract: https://github.com/Use-Refract/Refract
- Pine: https://github.com/cpalappillil/pine
- MagicTeX: https://github.com/ZoeLinUTS/MagicTeX-mcp
- Paperdesk: https://github.com/michael-L-i/paperdesk
- PaperDebugger: https://github.com/PaperDebugger/paperdebugger
- TexGuardian: https://github.com/arcAman07/TexGuardian
- TeXpert dataset and code: https://github.com/Sahil-R-Kale/TeXpert

## Citation and calendar policy

1. Cite claims in the body near the statement they support; a bibliography alone is insufficient.
2. Every citation key must resolve to a bibliography entry, and every listed source should be cited in the body when it materially supports the guide.
3. Group references by type when useful: books, research papers, educational guides, official documentation, and source-code repositories.
4. Record website and repository access dates in the Solar Hijri calendar. For standard academic traceability, retain the Gregorian publication year and add the verified Solar Hijri year in parentheses where practical.
5. Do not invent author names, publication years, DOIs, repository status, or user-provided handouts.
6. Repository README claims describe public project features only. They do not imply that a project has passed security, privacy, reproducibility, or quality audits.


## 6. Riemannian geometry, Lie groups, mathematical OCR, and vector graphics

- John M. Lee, *Introduction to Riemannian Manifolds*, 2nd ed., Graduate Texts in Mathematics 176, Springer, copyright 2018; eBook published 2 January 2019 (12 Dey 1397). Relevant chapters: Chapter 3, Riemannian Metrics (pp. 9–54); Chapter 7, Geodesics and Distance (pp. 151–191); and Chapter 9, Riemannian Submanifolds (pp. 225–262). DOI: https://doi.org/10.1007/978-3-319-91755-9. Author's page: https://sites.math.washington.edu/~lee/Books/RM/
- Brian C. Hall, *Lie Groups, Lie Algebras, and Representations: An Elementary Introduction*, 2nd ed., Graduate Texts in Mathematics 222, Springer; eBook published 11 May 2015 (21 Ordibehesht 1394). Second-edition pagination: Matrix Lie Groups (pp. 3–30), The Matrix Exponential (pp. 31–48), and Lie Algebras (pp. 49–75). DOI: https://doi.org/10.1007/978-3-319-13467-3
- Mathpix, *Process an Image: Math OCR API Documentation*. Documents printed and handwritten equations, mixed text/math, tables, and page layout: https://docs.mathpix.com/guides/image-ocr
- Kazi Abu Rousan, *ink2latex: Handwritten Mathematics to LaTeX on a Local Computer*, GitHub repository. Documents photo-to-stroke conversion, evaluation caveats, and separate noncommercial licences for code and model weights: https://github.com/aburousan/ink2latex
- Mahshad Mahdavi, Richard Zanibbi, Harold Mouchère, Christian Viard-Gaudin, and Utpal Garain, “ICDAR 2019 CROHME + TFD: Competition on Recognition of Handwritten Mathematical Expressions and Typeset Formula Detection,” *2019 International Conference on Document Analysis and Recognition (ICDAR)*, pp. 1533–1538, IEEE, 2019. DOI: https://doi.org/10.1109/ICDAR.2019.00247
- Till Tantau, the PGF/TikZ Team, and contributors, *PGF/TikZ: Create Graphics in TeX*, CTAN package documentation, version 3.1.12: https://ctan.org/pkg/pgf

**Access date for the general sources above:** ۱۸ آذر ۱۴۰۵; selected repository spot-checks, including TexGuardian, were repeated on ۱۹ آذر ۱۴۰۵.

## Interpretation notes

- The circle-arc/SO(2) worked example in the guide is an original pedagogical synthesis of standard concepts from Lee and Hall. It is not presented as a copied exercise or quotation from either book.
- CROHME benchmark percentages are competition-specific and must not be interpreted as expected accuracy for arbitrary phone photographs, mixed Persian notes, or a particular user's handwriting.
- Mathpix documentation establishes its stated OCR capabilities; language/script support for handwritten Persian prose must be checked separately.
- Mermaid's official documentation describes Mindmap as experimental; the package uses simple indentation-based syntax and keeps `.mmd` source files canonical.
- Overleaf's product documentation lists AI table/equation generation, TeXGPT, Error Assist, and Writefull language support; it also warns that specialized/custom LaTeX commands can lead to inaccurate Error Assist suggestions. These are assistance features, not a substitute for TeX compilation or scientific review.
- ColTex documents a project-aware agent that reads source and compile logs, test-compiles a private patch, and exposes a diff before user application. LatentDraft documents a local multi-file editor with live Tectonic compilation, SyncTeX and accept/reject agent edits. Refract documents diff-first edits, self-compilation and citation metadata checks. Pine documents local-first Codex integration and compile-before-commit behavior. These are README feature claims, not independent audits.
- The `ink2latex` repository is locally runnable and its code is publicly accessible, but the code and trained weights have non-commercial licence restrictions. Do not describe the complete toolchain as permissively open-source; review the code, model-weight, and asset licences separately before use.
- Prompt-impact scores in the guide are design heuristics. The cited research supports the need for task specification and validation, but does not measure the percentage gain caused by any particular prompt wording.


## 7. Open-source engineering repositories and CI

**Access date:** ۱۹ آذر ۱۴۰۵ (10 December 2026). Public README and documentation claims are treated as project-reported features, not independent audits. Release/version snapshots below were checked against the current official release or catalogue page where available.

- James Yu, Jerome Lelong, Takashi Tamura, Tecosaur, James Booth, and contributors, *LaTeX Workshop*, VS Code extension. The documentation describes `latexmk` recipes, optional ChkTeX linting, `latexindent` formatting, PDF preview, and SyncTeX; current README requires VS Code 1.114.0 or later. MIT licence shown by the repository: https://github.com/James-Yu/LaTeX-Workshop
- Patrick Förster and contributors, *TexLab*, Language Server Protocol implementation for LaTeX. The repository documents workspace features, configurable builds, and unit/integration tests (`cargo test`). Latest release observed: v5.26.0 (25 June 2026). GPL-3.0: https://github.com/latex-lsp/texlab
- The LaTeX Project, *l3build: A Testing and Building System for LaTeX*. The project describes unit tests, automated typesetting of code sources, and CTAN packaging. CTAN listed version 2026-09-09 on the inspection date. LPPL-1.3c: https://ctan.org/pkg/l3build
- Tectonic contributors, *Tectonic*. The repository describes a self-contained TeX/LaTeX engine; its bundle documentation records file lists and SHA-256 metadata. The project site listed version 0.17.0 (27 July 2026). Its open issue tracker included reports involving long BibTeX author lists, accented names, and build failures; test the target bibliography before adoption: https://github.com/tectonic-typesetting/tectonic
- Cheng Xu and contributors, *latex-action*. The GitHub Action documents containerized TeX Live, selectable distribution years, multiple engines, additional fonts/system packages, and artifact upload. Release 4.1.0 (2 April 2026) supports TeX Live 2026. MIT: https://github.com/xu-cheng/latex-action
- ColTex contributors, *ColTex*. The repository describes sandboxed compilation, private-copy agent edits, test compilation, diffs, versioning, and rollback on build regression. AGPL-3.0; third-party components have separate notices: https://github.com/coltexeditor/coltex
- Use-Refract contributors, *Refract*. The repository documents separate Git worktrees, per-file accept/reject diffs, project instructions, and optional bubblewrap compile sandboxing. Its README warns that the personal profile may run Tectonic with server permissions when sandboxing is unset. MIT: https://github.com/Use-Refract/Refract
- arcAman07, *TexGuardian*. The repository describes unified diff approval, rollback checkpoints, citation verification, PDF rendering and vision review. MIT; the README documents AWS Bedrock and OpenRouter as model providers: https://github.com/arcAman07/TexGuardian
- C. Palappillil, *Pine*. The repository documents read-only file operations, network-disabled Docker compilation, compile-before-commit, recovery drafts, and test gates. MIT: https://github.com/cpalappillil/pine. At the access date, only two commits were visible; treat it as an emerging design example rather than a mature production guarantee.
- tchauffi, *LatentDraft*. The repository documents a local single-user editor with Tectonic, SyncTeX and reviewable agent edits. AGPL-3.0; its README says the server has no authentication and binds to loopback by default: https://github.com/tchauffi/LatentDraft

### Interpretation and transfer limits

The transferable practices are baseline snapshots, isolated worktrees, diff-first review, compile-before-commit, rollback, least privilege, pinned build environments, CI artifacts, and distinct testing layers. `l3build` is designed for LaTeX package/class development and is not mandatory for ordinary documents. TexLab provides editor/LSP diagnostics, not a substitute for compiler or PDF QA. Tectonic should not be assumed equivalent to a full TeX Live distribution. Third-party GitHub Actions should be pinned to reviewed immutable SHAs in production; floating major tags are illustrative only.

The repositories differ in maturity, scope, and licensing. A public repository, self-hosted label, README feature, passing demo, or star count does not establish security, privacy, scientific correctness, accessibility, or long-term maintenance. Check current code, activity, releases, issues, CI, licence, dependencies, and deployment settings before adoption.


## 8. Academic discovery, book catalogues, lecture notes, and reference libraries

**Access date:** ۱۸ آذر ۱۴۰۵ (9 December 2026). These services are discovery/retrieval routes with different coverage; none should be treated as a complete index for every discipline.

- Crossref, *REST API: Retrieve Metadata*. DOI lookup and metadata deposited by publishers/members; not a general full-text repository: https://www.crossref.org/documentation/retrieve-metadata/rest-api
- OpenAlex, *API Reference* and *Searching*. Scholarly discovery across works including articles, books and chapters; full-text search is available only for a subset of works: https://help.openalex.org/api/ and https://help.openalex.org/api/searching/
- Allen Institute for AI, *Semantic Scholar Academic Graph API*. Paper search/matching, author records, citations and references: https://api.semanticscholar.org/api-docs/
- arXiv, *API User Manual*. Query interface, search fields, paging, sorting, and preprint record retrieval: https://info.arxiv.org/help/api/user-manual.html
- NCBI, *The E-utilities In-Depth*. Official Entrez API documentation for search and record retrieval, including PubMed: https://www.ncbi.nlm.nih.gov/books/NBK25499/
- Europe PMC, *RESTful Web Service*. Search and retrieval for biomedical publications and selected open full-text records: https://dev.europepmc.org/RestfulWebService
- Google for Developers, *Google Books API: Using the API*. Book/volume discovery and metadata fields including title, author, publisher, subject, and ISBN: https://developers.google.com/books/docs/v1/using
- Directory of Open Access Books, *DOAB*. Open-access scholarly book discovery and REST search endpoint: https://www.doabooks.org/ and https://directory.doabooks.org/rest/search
- MIT OpenCourseWare, *Get Started*. Public course materials include syllabi, lecture notes, reading lists, assignments and exams; some readings remain copyrighted and are not included: https://ocw.mit.edu/pages/get-started/
- OpenStax, *Higher Education*. Free, openly licensed, peer-reviewed textbooks and aligned course materials: https://openstax.org/higher-education
- Corporation for Digital Scholarship, *Zotero Web API v3*. Read-only library/collection/item API and search options; distinguish cloud metadata from local attachment access: https://www.zotero.org/support/dev/web_api/v3/basics

### Retrieval limits and interpretation

- Crossref metadata does not establish that the article full text was accessed. OpenAlex full-text search covers only a subset of works. Google Books preview/viewability varies by book.
- arXiv records are preprints unless a separate peer-reviewed version is verified.
- PubMed records do not imply free full text; use PMC, Europe PMC, publisher, or lawful library access.
- MIT OCW's public course materials do not necessarily include copyrighted items listed in a reading list.
- Zotero cloud and local APIs may expose different search/attachment capabilities; verify the exact mode before claiming that PDF text or private notes were searched.
- No user-private lecture note was claimed as reviewed for this edition; the documented workflow specifies how such notes should be searched when they are actually available in a future task.
