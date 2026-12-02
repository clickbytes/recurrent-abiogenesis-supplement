# Publication identity adjudication

On 2026-12-02 the coordinator and reviewer C independently checked the original PMC bibliography, Crossref DOI records and PubMed; reviewer C also checked the publisher destinations. See the signed [verification](verification-batch-001.md). Raw citation edges remain unchanged; corrections apply to canonical identity, not to the evidence of what the source originally asserted.

## Frølund DOI alias

CAN-2295 and CAN-2346 identify one publication. Crossref records for `10.1007/BF00164784` and `10.1007/s002530050481` agree on title, all three authors, journal, volume 43 and pages 755–761 in 1995. [PubMed 7546613](https://pubmed.ncbi.nlm.nih.gov/7546613/) and the [live publisher page](https://link.springer.com/article/10.1007/BF00164784) identify BF00164784. The alternate DOI's publisher destination was unavailable, but its deposited metadata identifies the same bibliographic item. Retain CAN-2346; preserve CAN-2295 as duplicate and the alternate DOI as a historical alias. Minor date/character-encoding differences remain metadata discrepancies, not a second experimental report. Queue the publication for v0.3.2.

## Distinct Beun publications

The [1999 paper](https://doi.org/10.1016/S0043-1354(98)00463-1), CAN-2553, has six authors, Water Research 33(10), 2283–2290. The [2002 airlift-reactor paper](https://doi.org/10.1016/S0043-1354(01)00250-0), CAN-014, has three authors, Water Research 36(3), 702–712; [PMID 11831218](https://pubmed.ncbi.nlm.nih.gov/11831218/) belongs to that 2002 paper. SRC-001's original PMC bibliography entry CR13 gives the 1999 details and DOI but incorrectly attaches that PMID. Keep both publications distinct, quarantine the wrong PMID from CAN-2553's canonical identifiers and retain the original erroneous edge for audit. Both remain in the broader-stage queue.

Counts continue to include the duplicate candidate record as a discovery/decision unit. Publication and study counts must not count that duplicate twice. Future imports route validated DOI aliases and adjudicated duplicate candidates to their retained identity.
