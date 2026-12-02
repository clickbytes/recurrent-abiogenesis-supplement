# PROTO-001 · Bibliographic identity verification batch 002

Reviewer C (`adapters_v2`), independently checked and signed 2026-12-02 UTC. The candidate register was read without alteration. The findings below address identity and evidence independence, not full-text eligibility.

| Candidates | Decision | Recommended handling |
| --- | --- | --- |
| CAN-025 and CAN-222 | **Duplicate database records of one publication.** | Keep CAN-025 as the stable candidate and CAN-222 as a resolvable duplicate alias. Merge discovery evidence, not the original provider rows. One publication for counting. |
| CAN-258 and CAN-282 | **Two separately issued versions with the same displayed study data.** | Keep distinct citation metadata and link CAN-282 to CAN-258 as the later, overlapping publication. Do not count the figures or study twice. Start full-text assessment with the earlier issue, supplementing from the later version only with version-specific provenance. |

## CAN-025 and CAN-222 · Muñoz et al.

The exact Europe PMC AGR core record for CAN-025 has the same article title, ordered author initials and last names, November 2003 date, journal, volume 25, issue 22 and pages 1905–1911 as the Springer and Crossref records for CAN-222. PubMed supplies the same DOI and bibliographic identity. The titles differ only by a terminal period in PubMed. The provider abstracts describe the same set of microalgae, cyanobacteria and bacterial cocultures and the same treatment and measured values, with typography differences in the units. The AGR record has no DOI or PMID of its own. Its missing identifiers are not contradictory evidence. [Europe PMC AGR core record](https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=SRC%3AAGR%20AND%20EXT_ID%3AIND43612493&resultType=core&format=json), [Springer article](https://link.springer.com/article/10.1023/B:BILE.0000003980.96235.fd), [PubMed 14719825](https://pubmed.ncbi.nlm.nih.gov/14719825/), [Crossref deposit](https://api.crossref.org/works/10.1023/B:BILE.0000003980.96235.FD).

- CAN-025 is Europe PMC `AGR:IND43612493`, formal screening metadata row 5. CAN-222 is Europe PMC `MED:14719825`, screening metadata row 202, DOI `10.1023/b:bile.0000003980.96235.fd` and PMID `14719825`.
- Preserve the distinct AGR and MED provenance and original assessments under one bibliographic identity. No evidence of a separate edition or report. This does not change the prior screening disposition by itself.

## CAN-258 and CAN-282 · Sedmak and Eleršek

Both Springer pages name the same two authors in the same order, journal and article title. Both report acceptance on January 28, 2005 and matching treatments and results in their abstracts. The publisher records are nonetheless genuinely separate issues. CAN-258 has August 2005 issue metadata and an October 15, 2005 online date. CAN-282 has May 2006 issue metadata and an April 28, 2006 online date. Both PubMed records and Crossref deposits match the respective issue coordinates. Keep the issue and online dates separate rather than treating the later DOI as a second index record for the identical issue. [Springer 2005](https://link.springer.com/article/10.1007/s00248-004-0189-1), [Springer 2006](https://link.springer.com/article/10.1007/s00248-006-9045-9), [PubMed 16215645](https://pubmed.ncbi.nlm.nih.gov/16215645/), [PubMed 16645927](https://pubmed.ncbi.nlm.nih.gov/16645927/), [Crossref 2005](https://api.crossref.org/works/10.1007/s00248-004-0189-1), [Crossref 2006](https://api.crossref.org/works/10.1007/s00248-006-9045-9).

| Candidate | Bibliographic identity | Formal screening metadata |
| --- | --- | --- |
| CAN-258 | *Microbial Ecology* 50(2), 298–305 (2005). DOI `10.1007/s00248-004-0189-1`, PMID `16215645`. | Europe PMC `MED:16215645`, row 238. |
| CAN-282 | *Microbial Ecology* 51(4), 508–515 (2006). DOI `10.1007/s00248-006-9045-9`, PMID `16645927`. | Europe PMC `MED:16645927`, row 262. |

**The displayed experiments are not independent.** I opened and compared all eight corresponding original Springer figure pairs for both issue records. Figs. 1, 2, 4 and 6 show the same cell positions and image fields, with rendition or contrast differences. Figs. 3, 5, 7 and 8 reproduce the same plotted traces or distributions, axes, time points, error bars or outlier marks. In Fig. 3, for instance, the cell-volume curves, both treatment arrows and the error-bar pattern coincide. The evidence supports a later republication or closely related version of the same evidentiary work. It does not support a second independent experiment or countable confirmation. [2005 Figure 3](https://media.springernature.com/lw1200/springer-static/image/art%3A10.1007%2Fs00248-004-0189-1/MediaObjects/NY00000189_FIG_03.gif), [2006 Figure 3](https://media.springernature.com/lw1200/springer-static/image/art%3A10.1007%2Fs00248-006-9045-9/MediaObjects/248_2006_9045_Fig3_HTML.gif).

The publisher article pages are subscription previews. I did not compare the complete typeset text, supplements or original measurement files. No explicit republication, correction or retraction link was found in the accessible publisher pages. The queried Crossref records have empty `relation` fields and no deposited update, and the PubMed XML has no `CommentsCorrections` entry. This is a reason to keep the editorial relationship unspecified, not a basis for treating the displayed measurements as independent. If later access reveals additional identifiable observations, retain their specific publication locator and test whether they are new before counting them.

## Provenance and disposition

The four Europe PMC discoveries are from `EUROPEPMC-PA`, manifest SHA-256 `192151c4ea6025b28a72d5aa7e20eb8d5ffdcb855a186cb79e113d18cc20f118`. The exact provider IDs and screening metadata row numbers are above. Raw Europe PMC core metadata, publisher HTML, PubMed XML, Crossref deposits and the directly retrieved figure renditions used for comparison are held in ignored `work/identity-batch002/`. No copyright-controlled images or article text were added to the tracked report.

**Signed finding:** Reviewer C recommends one bibliographic candidate for CAN-025/CAN-222 and separate citation manifests linked to a single evidence family for CAN-258/CAN-282. No changes were made to the registry or Git.

## Coordinator integration · 2026-12-02

CAN-222 is retained as a duplicate alias of CAN-025. Its original discovery paths and screening votes are preserved; DOI, PMID and both provider identifiers are available on the canonical record. The original import mappings remain an audit of import-time assignment. The coordinator also checked PubMed's authors, issue, pages and DOI against this report. Because the later independent screening raised unresolved physical-unit uncertainty, CAN-025 is reopened for full-text assessment instead of allowing an identity merge to silently discard that uncertainty. Earlier exclusions remain in the assessment history.

CAN-258 and CAN-282 remain separately identifiable candidates with distinct DOI/PMID and reciprocal version/dependency links. CAN-258 anchors their shared displayed evidence family. Both still require full-text assessment; an editorial designation or absence of additional text-only observations has not been established. Future extraction must retain version-specific locators and must not count matching panels as independent observations.
