# PROTO-001 · Seed citation traversal

The initial seed retrieval was performed on 2026-12-02 UTC, using the inclusive publication cutoff of 2026-12-02. It enumerates bibliographies and service-reported incoming and outgoing links. It does not establish an eligible-study count, replace independent screening, or close citation traversal.

| Seed | Publication | Identifiers |
| --- | --- | --- |
| SRC-001 | Milferstedt et al., *The importance of filamentous cyanobacteria in the development of oxygenic photogranules* | [PMC5738420](https://pmc.ncbi.nlm.nih.gov/articles/PMC5738420/), PMID 29263358, DOI 10.1038/s41598-017-16614-9 |
| SRC-002 | Trebuch et al., *High resolution functional analysis and community structure of photogranules* | [PMC10203304](https://pmc.ncbi.nlm.nih.gov/articles/PMC10203304/), PMID 36997724, DOI 10.1038/s41396-023-01394-0 |
| SRC-003 | Wilbanks et al., *Microscale sulfur cycling in the phototrophic pink berry consortia of the Sippewissett Salt Marsh* | [PMC4262008](https://pmc.ncbi.nlm.nih.gov/articles/PMC4262008/), PMID 24428801, DOI 10.1111/1462-2920.12388 |

## Europe PMC service coverage

For each seed the [Europe PMC REST service](https://dev.europepmc.org/RestfulWebService) was queried at `/MED/{PMID}/references` and `/MED/{PMID}/citations` with `page=1...`, `pageSize=25` and `format=json`. Each valid page was saved before moving on. The totals below are unfiltered provider counts, not counts of publications meeting the protocol. Unique counts are distinct returned source/identifier keys within that route, not reconciled publication counts. “Complete” means all pages required by the returned `hitCount` were saved and reconciled, not that the service indexes every edge.

| Seed | Direction | UTC start–end | Reported | Retrieved | Unique | Saved page row counts | Terminal state and recovered errors |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| SRC-001 | Backward | 16:31:19–16:37:00 | 39 | 39 | 39 | 25, 14 | Complete after 11 timeouts |
| SRC-001 | Forward | 16:31:19–16:34:08 | 71 | 71 | 71 | 25, 25, 21 | Complete after 4 timeouts |
| SRC-002 | Backward | 16:31:19–16:36:15 | 45 | 45 | 45 | 25, 20 | Complete after 8 timeouts |
| SRC-002 | Forward | 16:31:19–16:35:34 | 31 | 31 | 31 | 25, 6 | Complete after 7 timeouts |
| SRC-003 | Backward | 16:31:21–16:34:30 | 59 | 59 | 59 | 25, 25, 9 | Complete after 5 timeouts |
| SRC-003 | Forward | 16:32:05–16:34:30 | 72 | 72 | 72 | 25, 25, 22 | Complete after 5 timeouts |

## Published bibliographies and complementary providers

The main article bibliographies were opened via NCBI PMC EFetch JATS in one retrieval at 16:31:19–16:31:21 UTC. The stored entries preserve their published order, reference labels where present, local XML IDs, original citation metadata, and full citation text. The exact seed DOI was also queried for each Crossref reference deposit at 16:32:05–16:32:07 UTC. The SRC-001 Crossref request recovered after HTTP 429. Forwards, NCBI PubMed ELink was queried at 16:34:27–16:34:28 UTC for `pubmed_pubmed_citedin`. PubMed ELink exposes neither an independent hit count nor page totals in that response, so the recorded counts describe the returned link sets.

| Seed | Opened PMC version and bibliography entries | Crossref reported / retrieved / unique deposit keys | Bibliography entries with no Europe PMC backward match | Bibliography matches in Crossref by ID / title cue only / neither | PubMed ELink returned / unique forwards |
| --- | --- | --- | ---: | --- | --- |
| SRC-001 | PMC5738420.1, 74 of 74 label positions | 74 / 74 / 74 | 35 | 59 / 0 / 15 | 21 / 21 |
| SRC-002 | PMC10203304.1, 61 of 61 label positions | 61 / 61 / 61 | 16 | 55 / 0 / 6 | 7 / 7 |
| SRC-003 | PMC4262008.1, 91 of 91 bibliography entries | 91 / 91 / 91 | 32 | 56 / 2 / 33 | 46 / 46 |

The 83 unmatched bibliography entries are retained as discovery paths, including entries without a database identifier. An absent service link does not mean an absent published reference. Crossref deposit and bibliography counts can agree even when references lack matchable metadata. Matches use shared identifiers first, with exact normalised title only as a review cue. A concrete error was resolved for SRC-003 entries `b35` and `b36`, whose PMC records attach the 1985 paper's identifiers to both items. The 1984 paper is distinct and the correct DOI for `b35` is 10.1111/j.1574-6968.1984.tb00742.x, consistent with the Crossref seed deposit and the publisher. The raw mistaken identifiers are preserved separately. [1984 publication](https://academic.oup.com/femsle/article/22/3/283/584108)

The ELink returns were fully contained within the MED/PMID subset of the retrieved Europe PMC forward links for each seed. The 174 Europe PMC forward edges include 17 source records not returned as MED/PMID. Provider source IDs are preserved even when a DOI was not returned. PubMed EFetch enriched all 277 requested distinct PMIDs across directions. It supplied linked IDs and publication metadata, not abstract-stage decisions.

## Cutoff and versions

Retrieval was kept unfiltered to preserve reported counts. The candidate pool records cutoff evidence separately. No forward edge remained undated to the level of deciding whether it was before the cutoff after PubMed enrichment, publication-year checks, and four record-level checks. Citation entries without a clear year or public date remain in the pool and require adjudication if other eligibility criteria are met. Some journal issue dates do not represent first publication. The two OUP records PMID 42685249 and PMID 42466884 carry January issue metadata despite publisher online dates of 2026-09-02 and 2026-07-17, respectively. [PMID 42685249 publisher history](https://academic.oup.com/ismej/advance-article/doi/10.1093/ismejo/wrag225/8780322) · [PMID 42466884 publisher history](https://academic.oup.com/ismej/advance-article/doi/10.1093/ismejo/wrag190/8736525)

PPR1212790 is a forward discovery from SRC-001 and SRC-002. The bioRxiv version record gives 2026-04-29 as first posting for 10.64898/2026.04.28.721293. Its eLife reviewed preprint version 1 (10.7554/eLife.112517.1) is dated 2026-09-18. These are related public versions, not evidence of two independent studies. [bioRxiv version metadata](https://api.biorxiv.org/details/biorxiv/10.64898/2026.04.28.721293) · [eLife history](https://elifesciences.org/reviewed-preprints/112517)

## Screening handoff and stopping state

The ignored working directory `work/citations-B/` contains raw service pages and bibliography XML, per-route UTC/identifier/count/error summaries, the PubMed enrichment and matching audit, and `seed-citation-candidates.jsonl`. That export has 843 provenance edges (317 Europe PMC, 226 published bibliography, 226 Crossref, 74 PubMed ELink). An edge is one returned relationship with its seed and lookup path, not a deduplicated publication, screened record, or included study. Bibliography citation text, order, and provider IDs are available to resolve unlinked items. Neither unresolved identities nor incomplete fields were removed.

Use `rtk python catalog.py --citation-input work/citations-B/seed-citation-candidates.jsonl` to append proposed citation paths. Pass `--input` for one or more verified database exports if importing both methods together. The importer writes a working proposal only and records citation edges independently of formal query logs. It associates exact DOI and other durable identifiers where they agree, surfaces identifier conflicts, and leaves title-only cases for manual review.

Seed retrieval is complete for the six reported Europe PMC routes. Review traversal remains open. Import and reconcile this pool against database retrieval, record independent screening and access status, then traverse newly included publications in both directions. Do not declare the stopping pass complete while potentially eligible records or missing access could change its result.
