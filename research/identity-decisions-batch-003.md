# PROTO-001 · Bibliographic identity verification batch 003

Reviewer C (`adapters_v2`), signed 2026-12-02 UTC. Checked the current register and the citation-batch-002 proposal without changing either. Both DOI pairs are **registered aliases for one publication each**, not separately issued studies or versions. The DOI Foundation documents that `HS_ALIAS` points resolution to the other handle. [DOI resolution documentation](https://www.doi.org/the-identifier/resources/factsheets/doi-resolution-documentation)

| Candidate mapping | Canonical DOI | Registered alias | Disposition |
| --- | --- | --- | --- |
| CAN-022, no second candidate ID located | `10.1007/BF00335965` | `10.1007/s003740050181` | Retain CAN-022 and its existing evidence and stage assessment. Record the alias without opening a second candidate. |
| CAN-2525 and CAN-2670 | `10.1080/15230430.2001.12003413` | `10.2307/1552211` | Recommend preserving earlier CAN-2525 as primary candidate, recording CAN-2670 as its duplicate alias, and citing the canonical Taylor & Francis DOI. Preserve all ten discovery paths. |

## CAN-022 · Falchini, Sparvoli and Tomaselli

The registered Handle for `10.1007/s003740050181` explicitly points to `10.1007/BF00335965` in `HS_ALIAS`. The latter Handle and current Springer article identify the same target. Crossref carries both exact accessions with the same title, ordered author names (L. Falchini, E. Sparvoli, L. Tomaselli), journal (*Biology and Fertility of Soils*), volume 23, issue 3, and pages 346–352. The canonical article and its Crossref record date the issue October 1996. The alternate deposit gives November 1, 1996 but otherwise has the same bibliographic coordinates. This is a deposit discrepancy, not evidence for a new issue or experiment. The direct Springer URL for the alternate suffix returned 404 when bypassing alias resolution. [Alias Handle](https://doi.org/api/handles/10.1007/s003740050181), [canonical Handle](https://doi.org/api/handles/10.1007/BF00335965), [Springer article](https://link.springer.com/article/10.1007/BF00335965), [Crossref canonical deposit](https://api.crossref.org/works/10.1007/BF00335965), [Crossref alternate deposit](https://api.crossref.org/works/10.1007/s003740050181)

The register assigns only canonical DOI and Europe PMC `AGR:IND20552204` to CAN-022. Preserve that discovery with the spelling and identifier of its original provider. No second candidate with the alternate DOI appeared in the checked register or proposal. The fresh standalone AGR metadata query timed out, so the registered alias and primary publisher evidence establish identity independently of that route.

## CAN-2525 and CAN-2670 · Takeuchi, Kohshima and Seko

The archive Handle `10.2307/1552211` has both the stored JSTOR URL and an `HS_ALIAS` that designates `10.1080/15230430.2001.12003413`. DOI content negotiation for the archive key followed the alias to Crossref's canonical DOI and returned the same citation. Crossref's exact two-DOI filter returned one record, under the canonical DOI. This is direct registration evidence, not an inferred title-only match. [Archive Handle](https://doi.org/api/handles/10.2307/1552211), [canonical Handle](https://doi.org/api/handles/10.1080/15230430.2001.12003413), [Crossref exact pair query](https://api.crossref.org/works?filter=doi%3A10.2307%2F1552211%2Cdoi%3A10.1080%2F15230430.2001.12003413&rows=2)

The publisher's indexed PDF cover and original print header give the same three ordered authors, article title on Himalayan glacial cryoconite, *Arctic, Antarctic, and Alpine Research* 33(2), pages 115–122. The publication was issued May 2001. May 2, 2018 is the later online posting date in both the PDF cover and publisher deposit, not a second issue date. JSTOR's archive title matches, and the archive Handle points to stable item `1552211`. The direct JSTOR response was a verification interstitial and direct Taylor & Francis HTML/PDF returned 403. The publisher-indexed primary PDF was readable, but the two original files were not compared byte for byte. [Publisher-indexed PDF](https://www.tandfonline.com/doi/pdf/10.1080/15230430.2001.12003413#page=1), [JSTOR archive entry](https://www.jstor.org/stable/1552211), [CiNii archived bibliographic record](https://cir.nii.ac.jp/crid/1361699996153169152?lang=en)

- CAN-2525 has four discovery edges, from the Crossref and published PMC bibliographies for SRC-001 and SRC-004, using the JSTOR DOI. Retain all four with the literal archive DOI and locator.
- CAN-2670 has six discovery edges, from Europe PMC, Crossref and the HAL manuscript for SRC-005, and Europe PMC, Crossref and the indexed publisher bibliography for SRC-008, using the Taylor & Francis DOI. Retain all six under the same publication identity, with the original provider and locator.

As a screening handoff only, the indexed primary text describes a four-month in situ comparison starting with ground cryoconite, with later microscopy. This makes the paper a useful full-text review candidate for reassembly. It does not by itself establish timed functional retention in tracked fragments or replace independent visual verification.

## Checks and boundaries

I personally inspected the four raw DOI Handle records, the matching Crossref records, the Springer citation metadata, indexed Taylor & Francis publisher text, indexed JSTOR title and two NCBI PubMed ESearch results. The DOI query found no PubMed records for these identifiers and reported unrecognized phrases, so no PMID was assigned. Raw responses and UTC request outcomes are in ignored `work/identity-batch003/`. No files outside the assigned report and cache were edited.

**Signed finding:** Reviewer C recommends one publication identity for each registered canonical/alias DOI pair, with stable candidate and original provenance retained. This is identity adjudication only. Stage, eligibility and count of independently observed experiments remain separate decisions.

## Coordinator integration · 2026-12-02

The coordinator independently requested both alias Handle records and confirmed their `HS_ALIAS` values. Both canonical mappings are now in the register's DOI-alias map. CAN-022 retains its stage and decision. CAN-2525 retains the stable identity with the canonical Taylor & Francis DOI and all ten discovery paths; CAN-2670 remains a resolvable duplicate record with both identity assessments. Original provider paths retain their literal DOI assertions. No source or observation is approved through this identity decision. CAN-2525 is assigned to independent full-text batch FT-004.
