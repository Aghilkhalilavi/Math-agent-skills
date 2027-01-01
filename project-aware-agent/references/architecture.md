# Architecture — LaTeX Three-Stage Agent 1.6.5

## Architectural verdict

The recommended architecture is a **three-stage, role-separated pipeline with pluggable retrieval adapters and an evidence store**. It is suitable for LaTeX document production because planning/research, mutation/build, and acceptance review have different permissions and success criteria.

It is not a claim that three independent agents always exist. When the same model performs all stages in one context, the final pass is sequential self-review, not independent review. The runtime must declare the actual independence level.

## Components and boundaries

```text
User request + immutable inputs
          |
          v
Stage 1: Supervisor / Researcher
  |-- Intake, risk classification, baseline
  |-- Local corpus adapter
  |     |-- conversation uploads
  |     |-- Project files / knowledge
  |     |-- Library
  |     `-- authorized connectors
  |-- External discovery adapters
  |     |-- web search
  |     |-- scholarly metadata APIs/indexes
  |     |-- publisher / official documentation
  |     `-- university notes / open courseware
  |-- Normalize + deduplicate + source screening
  |-- Evidence store
  |     |-- Research log
  |     |-- Source register
  |     `-- Claim-to-source map
  `-- Approved Job Ticket
          |
          v
Stage 2: Builder / Typesetter (isolated candidate)
  |-- Minimal patch
  |-- Diff review
  |-- Build + bibliography + tests
  `-- PDF QA + environment manifest
          |
          v
Stage 3: Read-only Reviewer
  |-- Request and baseline compliance
  |-- Source/diff/build evidence
  |-- Content/math/reference checks
  |-- PDF visual checks
  `-- ACCEPTED / ACCEPTED_WITH_WARNINGS / REJECTED
          |
          v
Human approval / checkpoint / delivery
```

## Responsibilities

| Component | Owns | Must not do |
|---|---|---|
| Supervisor | Scope, research, risk, invariants, Job Ticket | Claim unperformed retrieval or silently alter scientific content |
| Local retrieval adapter | Search/read authorized user files | Assume a filename proves file access |
| External retrieval adapter | Discover/retrieve public or licensed sources | Bypass access controls or treat metadata as full text |
| Evidence store | Provenance, exact locations, claim/source links | Convert an empty register into research coverage |
| Builder | Approved source changes, build, tests, artifacts | Change protected content or self-approve |
| Reviewer | Read-only acceptance and reproducibility checks | Rely only on Builder's summary or edit candidate silently |

## Adapter contract

A retrieval adapter should expose, conceptually:

1. `discover(query, filters)` — returns result identifiers and metadata.
2. `retrieve(identifier_or_url)` — returns accessible content or a precise failure/access status.
3. `provenance(result)` — records platform, exact query, time, URL/ref, version, and source identity.
4. `evidence_location(content)` — records page, section, theorem, equation, paragraph, or file locator.

These are interface concepts, not assumed executable tool names. Map them to the host's actual Files, Web, API, or connector actions. If no adapter exists, mark that route `NOT RUN`.

## State machine

`RECEIVED -> BASELINED -> SPECIFIED -> RESEARCHED -> PATCHED -> BUILT -> QA -> REVIEWED`

- `ACCEPTED -> APPROVED -> DELIVERED`
- `ACCEPTED_WITH_WARNINGS -> DISCLOSED -> DELIVERED`
- `REJECTED -> REPAIR_TICKET -> PATCHED` (maximum three automated rounds)

## Permissions

- Supervisor: read project; create research records and Job Ticket; no source edits unless the user explicitly authorizes them.
- Builder: write only to the candidate workspace; no arbitrary network, package install, deletion, or shell escape by default.
- Reviewer: read-only access to baseline, candidate, diff, logs, and PDF.
- Human: approves semantic changes, external uploads, risky commands, installation, publication, and final release.

## Independence levels

- `EXTERNAL_REVIEWER`: an external human/reviewer; strongest practical separation.
- `SEPARATE_AGENT`: a distinct agent or context with a separate review pass.
- `SEQUENTIAL_SELF_REVIEW`: same model/runtime in a later role-isolated pass; report as limited independence.

Never label `SEQUENTIAL_SELF_REVIEW` as independent review.

## Failure and recovery

- Preserve baseline files and hashes.
- Reject only the candidate; do not roll back or overwrite the user's original.
- Return a narrow repair ticket containing file/line/page, severity, evidence, reproduction command, expected correction, and retest.
- Stop after three repair rounds or earlier if the next step requires new user authorization.
