# v0.3 discovery snapshot

Publication cutoff: 2026-12-02. This snapshot preserves database identifiers and the original query manifest; full text and abstracts are excluded. The manifest includes the checksum of local-only `metadata.jsonl`, which remains under ignored `work/literature/PROTO-001/v0.3/` for screening. The immutable retrieval manifest checksum is referenced by the Markdown candidate register.

| Query | Reported results | Returned results | Unique within query | Status |
| --- | ---: | ---: | ---: | --- |
| PUBMED-PG | 64 | 64 | 64 | complete |
| EUROPEPMC-PG | 55 | 55 | 55 | complete |
| PUBMED-PA | 318 | 318 | 318 | complete |
| EUROPEPMC-PA | 2223 | 2223 | 2223 | complete |

The search produced 2617 distinct database-native records before cross-database deduplication. The initial bibliography/citation pass adds 843 provenance edges; these are neither 843 unique publications nor studies. The integrated register currently has 2606 candidate records including calibration-known items, exclusions and unresolved identity matches. Formal screening is incomplete.

Identifiers, citation metadata and query counts are retained with provider and retrieval provenance. No third-party abstract, full text, figure or experimental dataset is redistributed in this directory. Provider content and primary publications retain their own reuse conditions. Database query completeness describes the defined search, not universal literature coverage.
