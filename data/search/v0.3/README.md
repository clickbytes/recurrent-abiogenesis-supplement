# v0.3 discovery snapshot

Publication cutoff: 2026-12-02. This snapshot preserves database identifiers and the original query manifest; full text and abstracts are excluded. The manifest includes the checksum of local-only `metadata.jsonl`, which remains under ignored `work/literature/PROTO-001/v0.3/` for screening. The immutable retrieval manifest checksum is referenced by the Markdown candidate register.

| Query | Reported results | Returned results | Unique within query | Status |
| --- | ---: | ---: | ---: | --- |
| PUBMED-PG | 64 | 64 | 64 | complete |
| EUROPEPMC-PG | 55 | 55 | 55 | complete |
| PUBMED-PA | 318 | 318 | 318 | complete |
| EUROPEPMC-PA | 2223 | 2223 | 2223 | complete |

The search produced 2617 distinct database-native records before cross-database deduplication. The initial bibliography/citation pass adds 843 provenance edges; batch 002 adds 930 edges for SRC-004–008. These are provenance paths, not distinct publications or studies. The second import adds 308 candidates while preserving all 2606 prior IDs and screening decisions, giving 2914 candidate records. Formal screening and bibliographic identity reconciliation remain incomplete.

Batch 002's public edge snapshot is in `citation-batch002/seed-citation-candidates.jsonl`, SHA-256 `ac0bdb159bbbad4e6131a520ac9910946c90ec69647b01ecf106a9507a852001`. The [traversal report](../../../research/citation-traversal-batch-002.md) separates complete service routes from inaccessible primary bibliographies. Nineteen backward edges have unresolved first-publication dates and remain for review. Private abstracts, raw primary documents and figure files remain in ignored working storage.

Identifiers, citation metadata and query counts are retained with provider and retrieval provenance. No third-party abstract, full text, figure or experimental dataset is redistributed in this directory. Provider content and primary publications retain their own reuse conditions. Database query completeness describes the defined search, not universal literature coverage.
