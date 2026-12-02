# PROTO-001 · Citation traversal batch 004

Reviewer C checked SRC-014 through SRC-019 on 2026-12-02 UTC. The inclusive cutoff is 2026-12-02. The frozen export contains 797 citation occurrences, 673 backward and 124 forward. The six seeds were the five newly included texts SRC-014–018 and the additional SRC-019. Each row retains the seed, lookup direction, service, local response, position and retrieval timestamp. [Protocol](PROTO-001.md)

## Coverage

| Seed | Europe PMC backward / forward | Crossref backward | Native seed bibliography | ELink forward | OpenCitations backward / forward | Semantic Scholar forward | Other forward |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| SRC-014 | 46 / 12 | 46 | 46 | 6 | — / 15 | 22 | 0 |
| SRC-015 | 87 / 0 | 87 | Access limited | 0 | — / 0 | 0 | 1 |
| SRC-016 | 71 / 5 | 71 | Access limited | 0 | — / 9 | 10 | 0 |
| SRC-017 | 0 / 0 (AGR) | 30 | Access limited | No PMID | 27 / 0 | 5 | 0 |
| SRC-018 | 40 / 3 | 40 | Access limited | 1 | — / 4 | 7 | 0 |
| SRC-019 | 41 / 4 | 41 | Access limited | 0 | — / 5 | 15 | 0 |

The ten Europe PMC MED routes reconcile the reported hits against actual rows on each page. The SRC-017 AGR reference and citation routes each returned zero, and exact DOI search found no MED record. Its Crossref deposit and the two OpenCitations DOI routes supplied complementary coverage. ELink returned link sets for all five MED seeds. Crossref counts above reflect deposited references. All seven OpenCitations lists agreed with the separately requested counts and with the number of unique OCIs. The Semantic Scholar lists had unique source-native citing IDs and no next page. Services reported different citing counts. Crossref reported incoming counts of 24, 0, 12, 1, 6 and 16 in seed order without enumerating those papers. Unqueried OpenCitations backward routes are marked with a dash. [Europe PMC](https://dev.europepmc.org/RestfulWebService) · [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) · [OpenCitations](https://api.opencitations.net/index/v2) · [Semantic Scholar](https://api.semanticscholar.org/api-docs/graph)

For SRC-014, I opened the publisher PDF and enumerated the 46 primary entries on pp. 947–949 in column order. Each exported occurrence has a page, column and ordinal. Thirty-nine entries had a directly recovered printed DOI, all present in the Crossref deposit. After conservative enrichment, 41 of the 46 primary entries matched Crossref by durable identifier. Five entries had no durable-ID or exact-title match. A match in list length alone did not establish identity. [Version of record](https://backend.production.deepblue-documents.lib.umich.edu/server/api/core/bitstreams/2e4a27ed-c464-4e6b-91bc-5b5684ed1119/content)

For SRC-015–019, ScienceDirect article and abstract requests returned access-denial pages. Elsevier article XML yielded core metadata for SRC-015–017 and rate limits for SRC-018–019. Exact DOI checks in Unpaywall returned no listed open copies. No native bibliography was independently enumerated for these five seeds. The deposited and indexed routes are available in full for this pass. If a primary bibliography becomes accessible, compare it against these occurrences before closing traversal. Prior screening reports document the native figures and supplements used for eligibility. [FT-006](screening/FT-006-adjudication.md) · [FT-007](screening/FT-007-adjudication.md)

For SRC-015, the forward lookup also recovered Huang et al. through its published reference list. Reference 54 on p. 661 cites the seed DOI. The citing article identifies DOI 10.18307/2026.0227 on p. 651. Its publication history gives March 6, 2026. This occurrence was present despite zero incoming hits in the four queried indexing services. [Citing publication](https://jlakes.alljournals.cn/hpkx/article/pdf/20260217#page=11) · [Publication history](https://www.geores.com.cn/hpkx/EN/10.18307/2026.0227)

## Cutoff and identity

Of the 797 occurrences, 516 have a date within cutoff, 253 an earlier year, and 22 a printed issue month entirely before cutoff. A month-level date establishes an upper bound and carries no imputed day. Four backward occurrences and two forward occurrences have unresolved first public dates. The forward DOIs are 10.1016/j.cej.2026.182401 and 10.1016/j.jwpe.2026.111259. Crossref reports December 2026 issues. Semantic Scholar reports September 1 and December 1 respectively. Check the original online publication histories before using either as a fully dated observation. No confirmed post-cutoff occurrence was removed.

The 87 SRC-015 Europe PMC backward occurrences include a repeated native target at bibliography positions 50 and 51. The response files show different cited positions on two adjacent pages. The frozen export retains both positions and their common target identifier. Within the five MED forward traversals, all seven ELink occurrences also appeared in the corresponding Europe PMC lists. PubMed enrichment recovered all 220 requested records and targeted Crossref enrichment recovered all 126 requested DOI records. Across routes, 774 occurrences have a title and 524 have matching abstract metadata. Abstracts remain in private working storage.

## Import check

The normal catalog importer mapped all 797 occurrences to 408 candidate IDs. Of these, 198 occurrences mapped to 80 existing candidates and 599 mapped to 328 new candidates. The proposal therefore increased the register from 3,614 to 3,942 candidates. Existing screening decisions and scientific records passed comparison against the input. No new identity conflict was registered.

The reproducible handoff is in ignored `work/citations-batch004/`. It includes `seed-citation-candidates.jsonl`, `screening-metadata.json`, `coordinator-proposal.md`, `assembly-summary.json`, `verification.json`, `checksums.json`, the raw responses and retrieval scripts. The export SHA-256 is `a81e634a4f1d022c78de5f2b0b5b22d2e48c6ee2ec634acd53d75f74a802c73d`. The checked base register SHA-256 is `e4e9cb5c26fc0d3dfa6ebe3e119b13d19ec9e0df8c11202952dcab6d210e8984`. Refresh the proposal if the authoritative register changes before integration. This handoff records discovery and importability. Subsequent independent screening determines eligibility.
