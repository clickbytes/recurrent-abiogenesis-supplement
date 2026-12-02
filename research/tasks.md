# Work and handoff ledger

## Current checkpoint

Branch: `version/v0.3`, started from integrated main `a4668e3`. Repository prose is English. The approved programme spans v0.3 through v0.5; this working edition must not be tagged or published until its scientific and technical gates close.

| Task | Owner | Files and IDs | Completion condition | Status |
| --- | --- | --- | --- | --- |
| M1 shared rules | Coordinator | AGENTS.md, CLAUDE.md | Delegation, ownership and release rules recorded | Implemented |
| M2 protocol and calibration | Coordinator and independent reviewers A/B | PROTO-001, calibration A/B, query audit | Twenty actual records independently assessed and reconciled before formal search | Complete 2026-12-02; 20/20 abstract and 5/5 full-text agreement; two recovery rounds |
| M3 retrieval | Retrieval agent | literature.py and its tests | Durable resume, bounded PubMed partitions, Europe PMC/Crossref and retry tests | Implemented; 20 adapter tests pass; no OpenAlex dependency |
| M3 build | Build agent and coordinator | build.py, build tests, workflows | S1/S2, URLs, links, rollback and package regression checks | Implemented and locally tested; final-commit Windows/Linux CI still required |
| M3 evidence register | Coordinator | review.py, records.md, S2, edition.json | Required fields, relationships, counts and generated approved tables | In progress |
| M4 corpus | Coordinator and catalog agent | Candidate IDs allocated by coordinator | Complete calibrated searches and reconciliation for v0.3 | Four formal queries complete: 2617 database-native records; combined formal/citation register has 2606 candidates. Screening and citation closure remain incomplete |
| M5 evidence | Extractor plus independent verifier | Source/study/series IDs allocated by coordinator | Every included source and series verified | Five approved source extractions, 70 approved observations; seven context-only records; three source extractions remain pending/partial. Nineteen campaign/material families recorded, including pending sources |
| M6 release | Coordinator and reviewers | Main text, manifests, final tables | Closed review, final-commit Windows/Linux previews and PDF/package QA | Pending M4/M5; Windows preview PDF build and initial 10-page visual inspection passed; GitHub identity check passed |
| M7 broader families | Unassigned | v0.3.1 then v0.3.2 | Same cutoff, complete queues and classification | Queued |

## Resumption order

Checkpoint update: TA-009 is integrated (14 pending, 31 excluded, five deferred; 46/50 initial agreement), completing nine paired batches through CAN-470. A/B now independently assess full-text eligibility FT-003 for CAN-021, CAN-022, CAN-025, CAN-029 and CAN-030. C continues citation traversal for SRC-004–008. Local validation and 53 tests pass. A working branch checkpoint is being prepared for cross-platform CI; scientific review, final PDF inspection and release remain incomplete.

Latest integration: TA-007 and TA-008 are also reconciled, completing paired title/abstract batches CAN-021–420. TA-007 routes 15 pending, 13 deferred and 22 excluded; TA-008 routes nine pending, 14 deferred and 27 excluded. TA-009 (CAN-421–470) is assigned to A/B. Reviewer C owns citation traversal for SRC-004–008 in `citation-traversal-batch-002.md` and ignored working caches. The signed second identity report is integrated: CAN-222 aliases CAN-025, whose full-text uncertainty is preserved by reopening it; CAN-258/282 remain distinct citations linked by shared displayed evidence. The following earlier batch notes remain an audit trail. The latest local suite has 52 passing tests and `build.py --check` passes; this does not establish release readiness.

Calibration is frozen at revision 1 and formal v0.3 retrieval is complete. The common cutoff is 2026-12-02. User-approved source substitution removes OpenAlex authentication as a requirement; Crossref enriches exact DOI metadata and deposited references. Seed citation traversal has imported 843 discovery edges; these are not counts of distinct publications. Traverse newly included sources and repeat to closure.

TA-001 through TA-006 are integrated (CAN-021–320). TA-004 independently agreed on 46/50 categories; coordinator routing retains 38 exclusions, eight current-stage full-text candidates and four later-stage candidates. TA-005 routes 27 excluded, 17 pending and six deferred; TA-006 routes 33 excluded, 13 pending and four deferred. Both independently agreed on 46/50 categories. Conservative routing of disputed records does not establish eligibility. TA-007 (CAN-321–370) is assigned independently to A and B. Reviewer C investigates possible duplicates/versions CAN-222 versus CAN-025 and CAN-282 versus CAN-258. Reviewers own only their respective assessment files; coordinator owns the register and adjudications.

Batch 002 verification is saved in `verification-batch-002.md` and integrated in the register. Exact clarifications and version-specific locators accompany approval of OBS-051–075. Ten proposed designs are consolidated into seven campaign/material families with original subdesign IDs preserved. OBS-076–082 have only limited figure/supplement verification and remain pending; SRC-006/007 remain partial. OBS-083–084 are context only. OBS-085–106 remain withheld pending original figure/supplement inspection. Do not infer whole-paper approval from a verified subset. Refresh manuscript progress prose and populated PDF review after these additions; final scientific and release closure remain outstanding.

Screen in batches of 50; extract in batches of five full texts. Each handoff lists personally opened publications and figures, changed files, checks, unresolved questions and proposed status. Follow references and citations until a complete pass adds no eligible studies. Mark inaccessible texts explicitly. Update counts by candidate, publication, study and observation series.

Before v0.4 preregister the functional threshold, sustained duration and sampling resolution for each dataset; 0.80 remains an illustrative model assumption. v0.5 assigns verdicts, supporting and conflicting observations, and a measurement that could change each verdict.
