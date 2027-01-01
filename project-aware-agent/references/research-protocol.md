# Research and Knowledge Retrieval Protocol — Skill 1.6.5

## 1. Research brief

Before searching, state:
- topic and exact question(s);
- target document/chapter and claims requiring evidence;
- discipline, level, language(s), and date range;
- required source types (books, articles, standards, official sites, lecture notes, datasets, repositories);
- research mode: `TARGETED`, `FOCUSED`, `SCOPING`, or `SYSTEMATIC`;
- inclusion/exclusion rules, expected outputs, access and licence constraints.

Use `TARGETED` for a narrow fact, `FOCUSED` for a chapter/section update, and `SCOPING`/`SYSTEMATIC` only when the documented method justifies those labels. Do not call an informal search systematic.

See `content-retrieval.md` for executable local search/reading and host adapter execution.

## 2. Local-first retrieval

When the task concerns an existing handout, thesis, paper, course, or previous work:
1. Search current conversation uploads and project files.
2. Search Project knowledge and Library when available and relevant.
3. Search explicitly authorized connectors only after confirming the action and access scope.
4. Use topical search for discovery, exact find for known phrases, and read/page rendering for verification.
5. Inspect page images for equations, diagrams, tables, handwriting, or layout.
6. Record filename, version/date, page/section, query, whether opened, and the relationship to the target document.
7. Preserve the original user material as immutable input. If it cannot be found/opened, state that and ask for the exact file; do not infer its contents.

User notes are primary evidence for the course/document's own terminology, ordering, assumptions, and instructor framing. External sources can verify or contextualize them but must not silently overwrite them. Record conflicts.

## 3. External adapters by source type

Use the host's actual web/API/connector tools; this catalogue is a routing guide, not a guarantee of API availability.

| Material | Discovery routes | Verification |
|---|---|---|
| Books/chapters | Publisher catalogues, library catalogues, Google Books, DOAB, OpenAlex | Edition, author/editor, publisher, ISBN/DOI, contents, exact chapter/page if accessible |
| Articles/proceedings | Crossref, OpenAlex, Semantic Scholar, subject indexes, publisher pages | DOI, title, authors, venue, year, version, corrections/retractions, exact evidence location |
| Preprints | arXiv and subject repositories | Version, submission history, peer-review status, relation to version of record |
| Biomedical literature | PubMed/NCBI, Europe PMC, PMC, publisher | Record versus full text, corrections, retractions, lawful access |
| Lecture notes/course material | User files, official university/course pages, instructor repositories, MIT OCW, OpenStax | Course code, instructor, term, lecture number, edition, licence, actual file opened |
| Official technical docs | LaTeX Project, CTAN, package/engine docs, standards bodies, official project docs | Exact version, release date, engine/class compatibility, relevant section |
| Personal reference library | Zotero or another manager only if connected/authorized | Library scope, item/attachment indexing, local/cloud API distinction, user permission |

## 4. Query design and search log

Create a reproducible query set:
- exact title/theorem/method + author/book + edition/chapter;
- concept + synonyms + alternate notation + English term;
- course code + topic + lecture notes + university;
- article title/DOI/author + publisher;
- official domain filters where supported.

Record exact query string, platform, date/time/timezone, filters, date range, result count, result identifiers, screening decision, and route not run. Use backward/forward citation chaining for important works where available. Deduplicate by DOI, ISBN, repository ID, or normalized title/author/version.

## 5. Source screening and evidence status

Use exactly one access status per source:
- `DISCOVERED` — search result only; not opened.
- `METADATA_VERIFIED` — bibliographic identity checked; content not reviewed.
- `ABSTRACT_ONLY` — abstract inspected.
- `PREVIEW_ONLY` — limited preview/snippet inspected.
- `FULL_TEXT_REVIEWED` — relevant full text actually opened and read.
- `USER_FILE_REVIEWED` — user-provided file actually opened; record page/section.
- `NOT_AVAILABLE` — attempted retrieval failed or lawful access unavailable.
- `EXCLUDED` — excluded with reason.

Do not use a page-specific claim from metadata or a search snippet. For `FULL_TEXT_REVIEWED` and `USER_FILE_REVIEWED`, record exact evidence location and the claim supported. If exact page/section cannot be determined, disclose that limitation.

## 6. Source quality and version checks

- Prefer official primary documentation for software, package, API, standard, and template behavior.
- Prefer authoritative books and peer-reviewed research for scholarly claims.
- Treat repositories as evidence of implemented software features, not peer-reviewed scientific results.
- Verify DOI/ISBN/title/author/year against publisher or trusted registry records.
- Check edition, preprint versus version of record, errata, corrections, retractions, and conflicts where relevant.
- Citation count, ranking, inclusion in a database, and repository stars are not quality proofs.
- Check licences for the exact text, code, font, model weights, dataset, figure, and supplementary asset.

## 7. Evidence synthesis

Maintain:
- Research Log: questions, exact queries, platforms, dates, filters, result counts, and exclusions.
- Source Register: identity, type, access status, licence, limitations, and decision.
- Evidence Matrix: exact location and claim supported.
- Claim-to-Source Map: each substantive changed claim linked to inspected evidence.

When sources conflict, show the competing definitions/results and provenance. Classify each proposed document change as preserve, clarify, qualify, correct, expand, or request user decision. Changes to equations, proofs, data, or scientific claims are R3 and require explicit authorization.

## 8. Legal access and honest reporting

Do not bypass paywalls, DRM, authentication, or access controls. Seek legal open versions, institutional/library access, or report unavailability. Do not reproduce long copyrighted passages. Never claim to have read a book, article, handout, or website unless the relevant content was actually retrieved.

A metadata API does not automatically provide full text. A Skill does not create internet access or private-file permission; missing adapters are `NOT RUN`.
