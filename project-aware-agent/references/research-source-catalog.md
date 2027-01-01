# Research Source Catalogue — Skill 1.6.5

**Checked:** 9 December 2026. Verify live documentation, API terms, limits, and coverage before each substantial research task. This catalogue is a starting map, not an exhaustive list or endorsement.

## 1. Books and book chapters

| Route | Best use | What it does not prove | Official entry point |
|---|---|---|---|
| Publisher catalogue/page | Edition, author/editor, ISBN, publication details, contents, errata, official access | That the entire book was read or is freely available | Publisher's official page for the exact title/edition |
| Google Books API | Discover books and bibliographic volume records; query by title, author, publisher, subject, ISBN (public-data API requests require an API key) | Full-book access; viewability/preview varies by title and region | https://developers.google.com/books/docs/v1/using |
| OpenAlex Works | Scholarly discovery for books and book chapters alongside articles and other works | Complete catalogue coverage or full text for every result | https://help.openalex.org/data/works/ |
| DOAB | Discover peer-reviewed open-access scholarly books from participating publishers | All scholarly books; a record alone does not validate every chapter claim | https://www.doabooks.org/ and https://directory.doabooks.org/rest/search |
| Library catalogues | Edition/holding/translation and discovery of books | Access to the full book without a library entitlement | Search the relevant national/university library catalogue |

**Book verification:** match exact edition, printing/revision if relevant, ISBN/DOI, publisher, year, editors, table of contents, and chapter/page. Page references must refer to the same edition actually inspected. A search snippet, catalogue entry, or limited preview is not full-text review.

## 2. Peer-reviewed articles, proceedings, and preprints

| Route | Best use | Limitation to record | Official documentation |
|---|---|---|---|
| OpenAlex | Broad scholarly discovery; search works, authors, sources, citations-related metadata, filters and open-access locations | Full text is searchable only for a subset; metadata/abstract is not the whole paper | https://help.openalex.org/api/ and https://help.openalex.org/api/searching/ |
| Crossref REST API | DOI lookup and deposited bibliographic metadata, publication relationships and corrections where deposited | Metadata registry, not a general full-text repository; deposits may be incomplete | https://www.crossref.org/documentation/retrieve-metadata/rest-api |
| Semantic Scholar Academic Graph API | Paper search/matching, authors, citations and references | API availability/rate limits may require a key; metadata fields vary | https://api.semanticscholar.org/api-docs/ |
| arXiv API | Preprint discovery and version history in supported fields | Preprint is not automatically peer-reviewed or the version of record | https://info.arxiv.org/help/api/user-manual.html |
| PubMed / NCBI E-utilities | Biomedical and life-science bibliographic search and record retrieval | PubMed record does not imply free full text; use PMC/publisher for text | https://www.ncbi.nlm.nih.gov/books/NBK25499/ |
| Europe PMC REST | Biomedical articles and preprints; open full-text subsets and linked metadata | Coverage and full-text rights vary by record | https://dev.europepmc.org/RestfulWebService |
| Publisher/proceedings page | Version of record, final metadata, corrections, supplementary files | Access may require subscription; do not bypass restrictions | Exact journal, conference, society, or publisher website |

**Article verification:** resolve DOI; cross-check title, authors, year, venue, volume/pages/article number; inspect publisher record; check retraction/correction/erratum and preprint-to-version-of-record links. Citation counts and search rank are context, not quality scores.

## 3. Lecture notes, course material, and open textbooks

| Route | Best use | Limitation to record | Official entry point |
|---|---|---|---|
| User conversation uploads / Project files | The user's exact lecture notes, handouts, PDFs, scans, Word files, and earlier drafts | Only accessible files can be claimed as reviewed; scans may require visual page inspection | Host file-search/read tools |
| User Library | Named/persistent files not attached to the current conversation | Search scope and file availability depend on host | Host Library search/read tools |
| Authorized connected drive/reference manager | Current shared course files or personal bibliography, when connector is available and authorized | Do not assume access to private folders, notes, or attachment text | Matching authorized connector |
| MIT OpenCourseWare | Public syllabi, lecture notes, reading lists, assignments, exams, and course materials | Some listed readings/course-pack items remain copyrighted and are not included under the OCW licence | https://ocw.mit.edu/pages/get-started/ |
| OpenStax | Free, openly licensed, peer-reviewed textbooks and aligned educational materials | Scope and level are title-specific; verify current edition/licence | https://openstax.org/higher-education |
| Official university/instructor repository | Lecture slides, course notes, problem sets, reading lists | Confirm instructor, course code, academic year, and whether archived | Official university or department domain |
| Zotero Web API / local API | Search authorized library items and collections; item searches support `qmode=everything` for full-text content | Do not assume every PDF is indexed or every local note is exposed; distinguish saved-search metadata from item search and verify local/cloud behaviour | https://www.zotero.org/support/dev/web_api/v3/basics |

**Course-note verification:** record institution, department, course code/title, instructor, semester/year, lecture number, exact page/slide, source URL or file ref, and licence/access terms. A syllabus reading list is not the same as a supplied lecture note.

## 4. Official websites, standards, and technical documentation

Prefer, in order: standards body or government; official project/vendor/maintainer docs; university/publisher; recognized professional society; maintained repository; reputable secondary explainer; community discussion. Record document version/release date, section, access date, and whether the source is archived. For software, inspect the actual versioned docs and release notes rather than relying only on a search snippet.

## 5. Query patterns

Use a mix of exact and conceptual queries. Examples (replace bracketed terms):

```text
"[exact theorem or method]" [book title] edition chapter
"[concept]" textbook "lecture notes" site:edu filetype:pdf
"[concept]" site:ocw.mit.edu [course code]
"[paper title]" DOI OR publisher
"[method]" systematic review 2022..2026
"[Persian term]" "[English equivalent]" [discipline]
"[course code]" syllabus lecture slides [university]
```

Keep the exact query string and filters. Search in Persian and English when the subject has both terminologies; add French/German/etc. when appropriate. For an important paper, search its references and newer citing works.

## 6. Access-status vocabulary

Use exactly one status per source:

- `DISCOVERED` — search result seen; source not opened.
- `METADATA_VERIFIED` — bibliographic identity checked; content not reviewed.
- `ABSTRACT_ONLY` — abstract inspected; full text not inspected.
- `PREVIEW_ONLY` — limited preview/snippet inspected.
- `FULL_TEXT_REVIEWED` — full relevant text was opened and read.
- `USER_FILE_REVIEWED` — user-provided file was opened; include page/section references.
- `NOT_AVAILABLE` — attempted retrieval failed or lawful access was unavailable.
- `EXCLUDED` — excluded with a reason (wrong topic, duplicate, retracted, weak source, out of date, etc.).

Never cite `DISCOVERED` or `METADATA_VERIFIED` as if the underlying argument was read. If a claim depends on details found only in full text, only `FULL_TEXT_REVIEWED` or `USER_FILE_REVIEWED` is sufficient.

## 7. Integrity, copyright, and limitations

- Do not bypass paywalls, DRM, authentication, or access controls. Use legal open versions, institutional/library access, or report unavailability.
- Check the licence of the exact PDF, dataset, software, model weights, figures, and supplementary asset; licences can differ.
- Do not reproduce long copyrighted passages. Prefer concise paraphrase with accurate citation; keep quotations short and necessary.
- Distinguish preprint, accepted manuscript, corrected version, and version of record.
- A database's inclusion, citation count, ranking, or API response does not establish methodological quality.
- A book's publisher page or table of contents does not support a page-specific claim unless the relevant passage was inspected.
- If search tools, local file access, or full text are unavailable, mark the route `NOT RUN`/`NOT AVAILABLE`; do not imply comprehensive coverage.
