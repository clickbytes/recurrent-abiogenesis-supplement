# PROTO-001 · Citation traversal batch 005

Reviewer C checked the four journal publications included at FT-008 and three related SSRN records on 2 December 2026 UTC. The inclusive cutoff is the same day. The import-ready export contains **624 citation occurrences**, 552 backward and 72 forward. Local response file, native position, service, seed and retrieval time are recorded for each occurrence. [Protocol](PROTO-001.md) · [FT-008 adjudication](screening/FT-008-adjudication.md)

## Journal coverage

| Seed | Europe PMC backward / forward | Crossref backward | OpenCitations backward / forward | ELink forward | Semantic Scholar forward | Primary citing bibliography |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SRC-020 | 39 / 2 | 39 | 35 / 1 | 0 | 6 | 1 |
| SRC-021 | 45 / 9 | 45 | 42 / 11 | 0 | 29 | 0 |
| SRC-022 | 60 / 0 | 60 | 54 / 1 | 0 | 1 | 0 |
| SRC-023 | 47 / 4 | 47 | 39 / 1 | 1 | 5 | 0 |

For each seed the full set of Europe PMC reference positions runs from 1 to the reported count exactly once. Separate checks reconciled the Crossref deposit count and list, OpenCitations list and count calls, PubMed ELink link sets, and unique Semantic Scholar identifiers with no further page. Crossref's incoming summary counts were 6, 27, 2 and 5 respectively. They do not enumerate the citing publications. [Europe PMC](https://dev.europepmc.org/RestfulWebService) · [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) · [OpenCitations](https://api.opencitations.net/index/v2) · [Semantic Scholar](https://api.semanticscholar.org/api-docs/graph)

SRC-020 Europe PMC positions 16 and 17 have the same generic author label and year zero, but their unstructured text identifies different references by Zhu and Yu (2014) and Xiang (2022). Crossref independently preserves both literal citations. Both positions and their original service provenance remain in the file. Three occurrences of incomplete SRC-022 references still lack a title. No unverified DOI was assigned.

I independently checked reference 63 on p. 23 of the citing Rajenthiram et al. review against the publisher's XML. The reference explicitly names the SRC-020 article and DOI. The PDF dates publication to 14 July 2026. Its citation also appears in the Semantic Scholar results. It remains a separate discovery occurrence for the same citing publication. [Citing PDF](https://mdpi-res.com/d_attachment/applsci/applsci-16-07045/article_deploy/applsci-16-07045.pdf#page=23) · [Publisher XML](https://mdpi-res.com/d_attachment/applsci/applsci-16-07045/article_deploy/applsci-16-07045.xml)

## Primary bibliographies and versions

I could not independently enumerate the native reference lists of the four journal seeds. Direct ScienceDirect requests returned HTTP 403. Elsevier XML returned metadata without a bibliography for SRC-021 and SRC-022 and HTTP 429 for SRC-020 and SRC-023. DOI redirects provided metadata landing pages. Unpaywall listed no open copy for SRC-020–022 and listed the SSRN submitted version of SRC-023. Indexed and deposited reference counts agree for each seed, but native-paper completeness remains unverified. [SRC-020](https://doi.org/10.1016/j.biortech.2025.132717) · [SRC-021](https://doi.org/10.1016/j.biortech.2025.132754) · [SRC-022](https://doi.org/10.1016/j.jenvman.2025.126741) · [SRC-023](https://doi.org/10.1016/j.jenvman.2025.126648)

- **SRC-021.** Crossref title searches recovered two SSRN identifiers under an earlier title. Both list the same nine authors in journal order and describe the same salinity and extracellular-polymer experiment. These are related version records. Whether the two posted files are identical remains unverified. For each DOI, Crossref had zero deposited references, and the OpenCitations counts and lists returned zero in both directions. Europe PMC lacked an exact DOI hit, Semantic Scholar returned HTTP 404, and SSRN delivery returned HTTP 403. [SSRN 5155407](https://doi.org/10.2139/ssrn.5155407) · [SSRN 5155409](https://doi.org/10.2139/ssrn.5155409)
- **SRC-023.** Unpaywall identified SSRN 5233411 as the submitted version. The registered title and author sequence agree with the journal article. Its Crossref deposit contained zero references, and OpenCitations returned zero edges in each direction. The exact Europe PMC search returned no record, Semantic Scholar returned HTTP 404, and SSRN page and PDF requests returned HTTP 403. [SSRN 5233411](https://doi.org/10.2139/ssrn.5233411)
- **SRC-020 and SRC-022.** Searches by title, authors and subject terms in Crossref's SSRN prefix and the public search index did not establish a matching preprint. The working audit retains candidate titles and URLs. SSRN metadata coverage and unavailable primary PDFs limit version and bibliography assessment.

## Cutoff and importer checks

Among the 624 occurrences, 433 have a publication date by the cutoff, 173 have a prior publication year, and 17 have a documented earlier issue month. One SRC-020 forward occurrence remains unscreened with unresolved first-public date. The iron-speciation article has a December 2026 journal issue, an August date in Semantic Scholar and an August Crossref registration. Registration alone does not date public availability. A separate SRC-021 citing paper with a February 2027 issue has a Europe PMC first-public date of 18 November 2026 and remains eligible for screening. No occurrence was removed as confirmed post-cutoff. [Iron-speciation article](https://doi.org/10.1016/j.jece.2026.124880) · [November publication](https://doi.org/10.1016/j.watres.2026.127378)

Exact-ID enrichment recovered all 135 requested PubMed records and all 76 requested Crossref DOI records. Across the frozen export, 621 occurrences have a title and 440 have associated abstract metadata. Abstracts and copyrighted working copies remain private.

The normal importer mapped 624 provenance-distinct occurrences to 253 candidates. Of those occurrences, 105 mapped to 36 existing candidates and 519 mapped to 217 new candidates. The proposal grew from 3,942 to 4,159 candidates with zero new identity conflicts. Existing selection decisions, publication, study and observation records passed comparison against the input.

The ignored handoff directory is `work/citations-batch005/`. Its `seed-citation-candidates.jsonl` SHA-256 is `c8f01fc5ceeb50326d5bb1812fe388d5a8f87005ce6f235cbe5dd7ebf87a2032`. The checked base register SHA-256 is `1c0eeb81a1fcf95f0aee56ee2f369c33e1bda6c179c5da7676dd6977c6eb2e1e`. Raw responses, private screening metadata, import proposal, route summaries, checksum inventory and checker are retained alongside the export. A later change to the authoritative register requires refreshing proposal overlap counts.
