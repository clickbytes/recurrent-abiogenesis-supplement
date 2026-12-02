# PROTO-001 · Known-item query recovery

Two preparatory rounds ran on 2026-12-02 before formal search. Requests were restricted to the 20 known PubMed identifiers and did not add formal candidate counts. All 20 records have PubMed abstracts inspected by both screeners; Europe PMC also returned all 20 in an exact identifier lookup.

The audit preserves [round 1](../data/calibration/query-recovery-round1.json), [round 2](../data/calibration/query-recovery-round2.json), and [Europe PMC indexing](../data/calibration/europe-pmc-indexing.json). Each query entry records exact effective syntax, endpoint, execution time, reported count, returned specimen IDs and PubMed translation/warnings. These are repository-authored audit records and factual identifiers; no third-party abstract text is redistributed.

| Target group | Applicable records | PubMed round 2 | Europe PMC round 2 |
| --- | --- | --- | --- |
| Discrete phototrophic aggregates, v0.3 | CAL-001–008 | 8/8 recovered across PG/PA | 8/8 recovered across PG/PA |
| Attached biofilms, mats and streamers, v0.3.1 | CAL-009–012 | 4/4 recovered by BM | 4/4 recovered by BM |
| Other aggregates, v0.3.2 | CAL-013–015 and CAL-020 | 4/4 recovered by OT | 4/4 recovered by OT |

Round 1 missed CAL-007 in the v0.3 PubMed query family and CAL-005/006/007 in the Europe PMC aggregate family. Added explicit pink-berry terminology and replaced Europe PMC multiword wildcard phrases with Boolean component groups. The final round recovered every calibration advance in its intended stage. This is a purposive known-item check, not an estimate of population sensitivity or specificity.

CAL-016–018 are exclusion-boundary examples and CAL-019 remains unclear. Their presence or absence in each query is retained in the raw audit; they are not counted as known eligible positives. CAL-019 was not recovered by these query families, but its explicit known-item discovery is preserved for full-text review in the broader-stage queue. No assumption of comprehensive coverage follows from 16/16 recovery of the calibration advances. Both services overlap substantially in MED records; deduplication retains all discovery paths.
