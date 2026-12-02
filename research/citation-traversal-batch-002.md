# PROTO-001 · Citation traversal batch 002

Reviewer C (`adapters_v2`), signed 2026-12-02 UTC. Backward and forward discovery for [SRC-004](SRC-004.md) through [SRC-008](SRC-008.md), using the frozen inclusive publication cutoff of 2026-12-02. This follows the [initial seed traversal](citation-traversal.md). It records discovery coverage, not eligibility, verified observations or review closure. SRC-006–008 retain the source-card access limits for scientific verification.

## Europe PMC service coverage

The [Europe PMC REST routes](https://dev.europepmc.org/RestfulWebService) `/MED/{PMID}/references` and `/MED/{PMID}/citations` used `page=1…`, `pageSize=25` and `format=json`. Each exact response was saved before advancing the checkpoint. The retrieval remained unfiltered so `hitCount` could be reconciled. “Complete” means all pages required by the service result were saved with stable reported counts and expected rows. It does not imply the index covers every published citation. Distinct keys use a provider ID, then DOI, then a metadata tuple fallback. The metric therefore is not a deduplicated publication count.

| Seed / PMID | Route | UTC start–end | Reported / saved / distinct keys | Saved page lengths |
| --- | --- | --- | ---: | --- |
| SRC-004 / 28697582 | Backward | 17:14:54–17:14:54 | 20 / 20 / 20 | 20 |
| SRC-004 / 28697582 | Forward | 17:14:54–17:14:57 | 30 / 30 / 30 | 25, 5 |
| SRC-005 / 31790233 | Backward | 17:14:54–17:15:02 | 56 / 56 / 53 | 25, 25, 6 |
| SRC-005 / 31790233 | Forward | 17:14:54–17:15:03 | 57 / 57 / 57 | 25, 25, 7 |
| SRC-006 / 30036752 | Backward | 17:14:54–17:14:57 | 44 / 44 / 44 | 25, 19 |
| SRC-006 / 30036752 | Forward | 17:14:54–17:15:21 | 81 / 81 / 81 | 25, 25, 25, 6 |
| SRC-007 / 34898377 | Backward | 17:14:57–17:15:11 | 70 / 70 / 70 | 25, 25, 20 |
| SRC-007 / 34898377 | Forward | 17:14:57–17:14:58 | 4 / 4 / 4 | 4 |
| SRC-008 / 32990745 | Backward | 17:14:58–17:15:19 | 63 / 63 / 63 | 25, 25, 13 |
| SRC-008 / 32990745 | Forward | 17:15:02–17:15:22 | 27 / 27 / 27 | 25, 2 |

All ten routes completed without failed page attempts. The 253 backward and 199 forward edges retain all provider occurrences. The three repeated SRC-005 fallback keys are undifferentiated records without title, DOI or native ID at separate cited positions. They are not proven publication duplicates. Locator-based edge keys retain each of those positions without inventing an ID.

## Complementary deposits and primary bibliographies

Exact seed DOI lookups at Crossref completed between 17:15:03 and 17:15:06 UTC. Distinct deposited keys are local to the seed bibliography. NCBI [PubMed ELink](https://www.ncbi.nlm.nih.gov/books/NBK25499/#chapter4.ELink) `pubmed_pubmed_citedin` returned one link set per seed at 17:15:24 UTC. It does not independently report an incoming-citation universe or page total. Forwards in the two services are not independent publications.

| Seed | Crossref reported / saved / distinct deposit keys | Independently inspected bibliography | ELink returned / distinct PMIDs |
| --- | ---: | --- | ---: |
| SRC-004 | 37 / 37 / 37 | All 37 entries in PMC5503847.1 JATS, retrieved 17:14:54 UTC. [PMC VoR](https://pmc.ncbi.nlm.nih.gov/articles/PMC5503847/) | 11 / 11 |
| SRC-005 | 56 / 56 / 56 | All 46 numbered entries from the archived HAL v1 author PDF, pages 17–19. The fresh HAL URL served a verification interstitial and the ACS HTML returned 403. The HAL bibliography is not asserted equivalent to the 56-entry deposited ACS bibliography. [HAL v1](https://hal.inrae.fr/hal-02629305/document), [ACS VoR](https://pubs.acs.org/doi/10.1021/acs.est.9b04745) | 8 / 8 |
| SRC-006 | 44 / 44 / 44 | 16 entries visible in the indexed Elsevier preview, which reports 44. Direct full and abstract URLs returned 403. Unseen original positions are not recorded as primary bibliography edges. [Elsevier preview](https://www.sciencedirect.com/science/article/abs/pii/S0304389418305818) | 5 / 5 |
| SRC-007 | 70 / 70 / 70 | No independently enumerated main bibliography. Direct article and references URLs returned 403. Publisher discovery metadata and complete deposit are separate from a primary bibliography. [Taylor & Francis article](https://www.tandfonline.com/doi/full/10.1080/09593330.2021.2014577) | 1 / 1 |
| SRC-008 | 63 / 63 / 63 | All 63 entries enumerated from indexed primary PDF text, pp. 11–13. Direct VoR PDF/HTML returned 403, so this is not visual inspection of the original pages, figures or supplement. [OUP indexed VoR](https://academic.oup.com/femsec/article-pdf/96/11/fiaa199/34470030/fiaa199.pdf#page=11) | 21 / 21 |

Comparing bibliography entries with the Crossref deposit by durable ID / title cue only / neither gave 31 / 0 / 6 for SRC-004, 36 / 3 / 7 for SRC-005, 10 / 6 / 0 for the 16 accessible SRC-006 entries and 56 / 5 / 2 for SRC-008. Missing matches do not establish omissions. Some entries lacked identifiers in both routes. The optional DOI transfer for bibliographies lacking native identifiers required a unique durable candidate with exact normalized cited title, first-author agreement and a compatible cited year. Title similarity alone never joined candidates.

ELink was fully contained in the Europe PMC forward PMID subset for four seeds. For SRC-006, PMID 36809517 appeared in ELink but not the retrieved Europe PMC forward result, so the provenance is retained as a distinct route. Europe PMC additionally returned two PPR edges. [PMID 36809517](https://pubmed.ncbi.nlm.nih.gov/36809517/)

## Cutoff and identity notes

- The 930 exported edges comprise 669 dated within cutoff, 242 with a pre-cutoff year, and 19 unresolved first-public dates, all backward. There were zero confirmed post-cutoff edges. Possible or undated records are retained for adjudication rather than equating no date to an exclusion.
- The latest-year forward records requiring a separate check were bioRxiv PPR1289667 (version 1 posted July 31, 2026), PMID 42417725 (OUP VoR published July 8, 2026), and PMID 42685249 (OUP online September 2, 2026 using the retained prior-batch check rather than misleading issue metadata). The export retains exact source and date-check pointers. The first is a preprint, not assumed equivalent to any later version. [bioRxiv version metadata](https://api.biorxiv.org/details/biorxiv/10.64898/2026.07.31.742098), [OUP VoR first page at GFZ](https://gfzpublic.gfz.de/pubman/item/item_5039622_3/component/file_5039945/5039622.pdf#page=1), [OUP online article history](https://academic.oup.com/ismej/advance-article/doi/10.1093/ismejo/wrag225/8780322)
- SRC-004 PMC CR28 identifies Tamulonis and Kaandorp’s model paper. The Crossref unstructured string instead embeds DOI `10.3390/life4040968` for a different cyanobacterial publication. Its structured DOI `10.3390/life4030433` agrees with the primary citation title and pages. Both literal assertions remain in their raw locations, but the wrong DOI was not used for merging. [Tamulonis and Kaandorp](https://pubmed.ncbi.nlm.nih.gov/25370380/), [article pointed to by the erroneous DOI](https://pubmed.ncbi.nlm.nih.gov/25517133/)
- SRC-004 cites Takeuchi, Kohshima and Seko 2001 through DOI `10.2307/1552211`; other seeds use the Taylor & Francis DOI `10.1080/15230430.2001.12003413`. The JSTOR archived title and the Taylor & Francis publication coordinates point to the same 2001 paper, not independent evidence. Both identifiers were left in their source paths for coordinator identity adjudication. [JSTOR archive](https://www.jstor.org/stable/1552211), [Taylor & Francis DOI deposit](https://api.crossref.org/works/10.1080/15230430.2001.12003413)
- SRC-007 position 22 asserts the incomplete DOI stem `10.1002/ep` in both services. It did not resolve and is preserved as an assertion only, not a matchable DOI. Position 40 asserts `10.1146/annurev.ento.31.1.1`, which did not enrich by exact DOI. A matching journal volume and first-page cue suggests Pinder’s freshwater Chironomidae review, but without an accessible original citation this is a lead only. [Annual Reviews volume](https://www.annualreviews.org/content/journals/ento/31/1)

## Screening handoff

`work/citations-batch002/seed-citation-candidates.jsonl` has 930 distinct schema-valid edges, formed from 452 Europe PMC rows, 270 Crossref deposits, 162 inspected bibliography entries and 46 ELink rows. Across this export there are 409 distinct DOI strings, 330 PMIDs, 76 PMCIDs and 332 Europe PMC endpoint identifiers. The namespaces overlap, so their counts must not be added. Sixty-three edges lack a durable identifier and require review by source location. The catalog reader and a nonmutating catalog proposal both accepted the export. SHA-256 `ac0bdb159bbbad4e6131a520ac9910946c90ec69647b01ecf106a9507a852001`.

PubMed exact-ID EFetch returned all 330 requested records. Exact-DOI Crossref queries enriched 78 of 80 requested DOI keys not in that PubMed set. The optional Europe PMC core metadata enrichment timed out and is not reported as complete. Provider citations, linked article titles and year evidence remain available without that route. The private screening metadata map contains 408 exact-key records and 340 abstracts. These are metadata keys, not a publication count. The raw page and deposit bytes, primary bibliography locators, per-route/query UTC/checkpoint files, unresolved date rows and checksums remain under the ignored batch directory. No abstracts or original document copies are included in this tracked report.

Run the proposal importer with `rtk proxy py -3 catalog.py --citation-input work/citations-batch002/seed-citation-candidates.jsonl --output work/citations-batch002/proposed-register.md`. The authoritative register and new assignments remain coordinator-owned. Retain the unresolved dates and bibliographic identity leads, then independently screen the reconciled records. The incomplete original bibliography access and open downstream screening and traversal mean the protocol stopping condition is not met.
