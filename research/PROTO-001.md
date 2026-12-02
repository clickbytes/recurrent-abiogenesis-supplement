# PROTO-001 · Evidence review of microbial aggregate histories

## Status and scope

Frozen protocol revision 1 on 2026-12-02 after independent calibration and two rounds of known-item recovery. The inclusive publication cutoff is 2026-12-02, the date formal retrieval starts. Search completion is recorded separately in retrieval manifests and must not be inferred from this freeze. The coordinator freezes the calibrated protocol before formal screening and sets the inclusive publication cutoff to the actual start date of formal searching. Use the same cutoff for v0.3–v0.3.2 even when retrieval runs take place later. Record retrieval and citation-traversal timestamps separately, in UTC. The adapter lower bound of 1800-01-01 is an operational database range; flag any earlier publication or ambiguous publication date for adjudication rather than silently dropping it. Assess publicly available versions by first public publication date, including qualifying preprints. Do not silently use a post-cutoff version to supply new evidence.

The review asks what direct observations in a microbial aggregate support its formation, cohesion, structural or functional persistence, breakup, regrowth or functional recovery, and what would distinguish surviving activity, recovery assisted by retained organisation, and environmental reassembly. The latter mechanisms can coexist. This is an evidence map, not a pooled effectiveness estimate.

| Stage | Observation scope | What counts as a boundary |
| --- | --- | --- |
| v0.3 | Oxygenic photogranules and other discrete phototrophic aggregates | A recognisably bounded particulate body whose phototrophic organisms are part of the aggregate. Engineered and natural assemblages qualify, whether suspended, settled or temporarily fixed for measurement. |
| v0.3.1 | Surface-attached biofilms, microbial mats, microbial streamers and other filamentous assemblies, and fragments from these structures | Attachment, mat or filamentous assembly is the parent organisation. A detached fragment retains the classification of that parent instead of being relabelled a discrete photogranule simply because it is now free. |
| v0.3.2 | Remaining microbial aggregates, including flocs, aerobic and anaerobic granules, fungal pellets and qualifying colonies | The observed entity must be a physical aggregate, not merely a named consortium, strain mixture or enrichment. Aggregating colonies qualify when the measured biological property is of the organised microbial structure. |

Classify at the experiment or observation-series level. A study may compare more than one system, and a publication may report several experiments. Keep the publication card and linked records rather than duplicating the publication. When origin is unknown, record that uncertainty and use the observed system provisionally. v0.4 analyses available time series from this review. v0.5 synthesises claim verdicts and proposes a discriminating measurement.

## Eligibility

Include a peer-reviewed primary article or a primary preprint with original empirical observations on an in-scope group of spatially associated microorganisms. Mark version and peer-review status independently. Eligible observations include any of the following:

- Formation, aggregation, consolidation, development or organisation and structure resolved at the aggregate scale, including one-time microscopy or direct mechanical observation.
- Cohesion or disruption, loss of structure, detachment, dispersal, breakup or fragment tracking.
- Structural persistence or change over time, including unpaired population observations whose scale is explicitly recorded.
- Aggregate-linked physiological function, regrowth or recovery, including functions other than oxygen production and measurements on intact aggregate material. Whole-community measurements may qualify only when they are attributable to an identified aggregate system, not to an undifferentiated culture or reactor with no link to the aggregate.

No breakup, oxygen assay, time series, specific taxon, habitat, scale, comparator or open-data requirement applies at inclusion. Distinguish in-situ versus experimental separation, natural versus imposed fragmentation and deliberate rearrangement versus unknown exposure. At screening, an abstract that does not resolve eligibility should advance to full text where feasible. Quantitative data are not required if the primary empirical observation is locatable and interpretable.

Exclude reviews, editorials and commentaries, conference abstracts without a qualifying full report, patents, and purely theoretical or simulated work without qualifying empirical observations. Keep useful non-primary reports for discovery only. Exclude a physical association lacking an observed microbial aggregate or a report lacking any in-scope observation. In-scope systems belonging to a later stage are queued, not excluded. Apply no language filter. Record interpretation or translation limitations at the record and evidence-location level.

## Search sources and vocabulary

Use PubMed and Europe PMC plus backwards references and forwards citations, with Crossref for exact DOI metadata and deposited reference enrichment. The user approved this account-free substitution on 2026-12-02. OpenAlex is no longer a required retrieval gate. PubMed uses Title/Abstract tags, which also cover author keywords where supplied, with quoted phrases and truncation where appropriate. Europe PMC uses TITLE_ABS with Boolean grouping and no language, open-access or publication-type filters. Its overlap with PubMed is reported explicitly; these are not claimed to be independent corpora. Crossref relevance-ranked bibliographic queries are not equivalent to exhaustive Boolean title/abstract searches and are not used as a completeness gate. Adapter date filters and paging parameters are recorded with each run. Report database-specific parsing, stemming or metadata gaps rather than treating the two queries as equivalent. Check during calibration that phrase parsing and indexed-field coverage do not miss known positives. [PubMed User Guide](https://pubmed.ncbi.nlm.nih.gov/help/) · [Europe PMC search documentation](https://europepmc.org/RestfulWebService) · [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)

| Query suffix | Vocabulary family | Process requirement |
| --- | --- | --- |
| PG | Photogranules, photogranulation, oxygenic photogranules, joined and split spellings | None |
| PA | Algal–bacterial granules and aggregates, microalgal–bacterial aggregates, phototrophic and cyanobacterial aggregates and granules, phototrophic consortia and berries, cryoconite | At least one process term |
| BM | Biofilms, microbial and phototrophic mats, streamers and filamentous assemblies | At least one process term |
| OT | Microbial aggregates, floc and flocculation, aerobic and anaerobic granules, fungal pellets and aggregates, colonies and consortia | At least one process term |

Process vocabulary encompasses formation, aggregation, granulation, development, structure and organisation, stratification, cohesion, disintegration, detachment, fragmentation, breakup and breakage, disruption, dispersal, regrowth, regeneration, reassembly, persistence, recovery, function, activity, respiration and photosynthesis. The queries are discovery tools, not eligibility tests. Match concept variants through explicit spelling and number variants or database-specific truncation/stemming, with actual matching checked during calibration.

### Machine-readable retrieval definitions

```json literature
{
  "protocol": "PROTO-001",
  "earliest_publication_date": "1800-01-01",
  "publication_cutoff": "2026-12-02",
  "calibration_status": "complete",
  "queries": [
    {
      "id": "PUBMED-PG",
      "stage": "v0.3",
      "database": "pubmed",
      "term": "(photogranul*[tiab] OR \"photo granul*\"[tiab] OR photo-granul*[tiab] OR \"oxygenic photogranul*\"[tiab])"
    },
    {
      "id": "EUROPEPMC-PG",
      "stage": "v0.3",
      "database": "europe_pmc",
      "term": "TITLE_ABS:((photogranul* OR \"photo granul*\" OR photo-granul* OR \"oxygenic photogranul*\"))"
    },
    {
      "id": "PUBMED-PA",
      "stage": "v0.3",
      "database": "pubmed",
      "term": "(\"pink berr*\"[tiab] OR \"algal bacterial granul*\"[tiab] OR \"algal-bacterial granul*\"[tiab] OR \"algal bacteri* aggregat*\"[tiab] OR \"microalgal bacteri* aggregat*\"[tiab] OR \"microalgal-bacterial aggregat*\"[tiab] OR \"microalgae bacterial granul*\"[tiab] OR \"microalgae-bacteria aggregat*\"[tiab] OR \"microalgae bacteria aggregat*\"[tiab] OR \"algae-bacteria aggregat*\"[tiab] OR cryoconit*[tiab] OR \"phototroph* aggregat*\"[tiab] OR \"phototroph* granul*\"[tiab] OR \"cyanobacter* aggregat*\"[tiab] OR \"cyanobacter* granul*\"[tiab] OR \"phototroph* consorti*\"[tiab] OR \"phototroph* berr*\"[tiab]) AND (formati*[tiab] OR aggregat*[tiab] OR granulati*[tiab] OR develop*[tiab] OR structur*[tiab] OR cohesi*[tiab] OR disintegrat*[tiab] OR detach*[tiab] OR breakag*[tiab] OR stratif*[tiab] OR \"re-growth\"[tiab] OR fragment*[tiab] OR breakup[tiab] OR break-up[tiab] OR disrupt*[tiab] OR dispers*[tiab] OR regrow*[tiab] OR regenerat*[tiab] OR reassembl*[tiab] OR persist*[tiab] OR recover*[tiab] OR function*[tiab] OR activit*[tiab] OR respirat*[tiab] OR photosynth*[tiab])"
    },
    {
      "id": "EUROPEPMC-PA",
      "stage": "v0.3",
      "database": "europe_pmc",
      "term": "TITLE_ABS:((((alga* OR microalga*) AND bacter* AND (granul* OR aggregat*)) OR cryoconit* OR ((phototroph* OR cyanobacter*) AND (aggregat* OR granul* OR consorti* OR berr*)) OR \"pink berry\" OR \"pink berries\") AND (formati* OR aggregat* OR granulati* OR develop* OR structur* OR organis* OR organiz* OR cohesi* OR disintegrat* OR detach* OR breakag* OR stratif* OR fragment* OR breakup OR break-up OR disrupt* OR dispers* OR regrow* OR regenerat* OR reassembl* OR persist* OR recover* OR function* OR activit* OR respirat* OR photosynth*))"
    },
    {
      "id": "PUBMED-BM",
      "stage": "v0.3.1",
      "database": "pubmed",
      "term": "(biofilm*[tiab] OR \"bio film*\"[tiab] OR bio-film*[tiab] OR \"microbial mat*\"[tiab] OR \"bacteri* mat*\"[tiab] OR \"cyanobacter* mat*\"[tiab] OR \"microbial streamer*\"[tiab] OR \"biofilm streamer*\"[tiab] OR \"phototroph* biofilm*\"[tiab] OR \"filamentous microbial structur*\"[tiab]) AND (formati*[tiab] OR aggregat*[tiab] OR granulati*[tiab] OR develop*[tiab] OR structur*[tiab] OR cohesi*[tiab] OR disintegrat*[tiab] OR detach*[tiab] OR breakag*[tiab] OR stratif*[tiab] OR \"re-growth\"[tiab] OR fragment*[tiab] OR breakup[tiab] OR break-up[tiab] OR disrupt*[tiab] OR dispers*[tiab] OR regrow*[tiab] OR regenerat*[tiab] OR reassembl*[tiab] OR persist*[tiab] OR recover*[tiab] OR function*[tiab] OR activit*[tiab] OR respirat*[tiab] OR photosynth*[tiab])"
    },
    {
      "id": "EUROPEPMC-BM",
      "stage": "v0.3.1",
      "database": "europe_pmc",
      "term": "TITLE_ABS:((biofilm* OR \"bio film\" OR \"bio films\" OR ((microbial OR bacter* OR cyanobacter* OR phototroph*) AND mat*) OR streamer* OR (filamentous AND microbial AND structur*)) AND (formati* OR aggregat* OR granulati* OR develop* OR structur* OR organis* OR organiz* OR cohesi* OR disintegrat* OR detach* OR breakag* OR stratif* OR fragment* OR breakup OR break-up OR disrupt* OR dispers* OR regrow* OR regenerat* OR reassembl* OR persist* OR recover* OR function* OR activit* OR respirat* OR photosynth*))"
    },
    {
      "id": "PUBMED-OT",
      "stage": "v0.3.2",
      "database": "pubmed",
      "term": "(\"microbial aggregat*\"[tiab] OR \"bacteri* aggregat*\"[tiab] OR floc*[tiab] OR \"aerobic granul*\"[tiab] OR \"anaerobic granul*\"[tiab] OR \"fungal pellet*\"[tiab] OR \"fungal aggregat*\"[tiab] OR \"microbial colon*\"[tiab] OR \"bacteri* colon*\"[tiab] OR \"microbial consorti*\"[tiab]) AND (formati*[tiab] OR aggregat*[tiab] OR granulati*[tiab] OR develop*[tiab] OR structur*[tiab] OR cohesi*[tiab] OR disintegrat*[tiab] OR detach*[tiab] OR breakag*[tiab] OR stratif*[tiab] OR \"re-growth\"[tiab] OR fragment*[tiab] OR breakup[tiab] OR break-up[tiab] OR disrupt*[tiab] OR dispers*[tiab] OR regrow*[tiab] OR regenerat*[tiab] OR reassembl*[tiab] OR persist*[tiab] OR recover*[tiab] OR function*[tiab] OR activit*[tiab] OR respirat*[tiab] OR photosynth*[tiab])"
    },
    {
      "id": "EUROPEPMC-OT",
      "stage": "v0.3.2",
      "database": "europe_pmc",
      "term": "TITLE_ABS:((((microbial OR bacter*) AND aggregat*) OR floc* OR ((aerobic OR anaerobic) AND granul*) OR (fungal AND (pellet* OR aggregat*)) OR ((microbial OR bacter*) AND (colon* OR consorti*))) AND (formati* OR aggregat* OR granulati* OR develop* OR structur* OR organis* OR organiz* OR cohesi* OR disintegrat* OR detach* OR breakag* OR stratif* OR fragment* OR breakup OR break-up OR disrupt* OR dispers* OR regrow* OR regenerat* OR reassembl* OR persist* OR recover* OR function* OR activit* OR respirat* OR photosynth*))"
    }
  ],
  "supplementary_sources": [
    {
      "database": "crossref",
      "role": "Exact DOI metadata, version relationships and deposited references; no equivalent exhaustive title/abstract search claimed"
    },
    {
      "database": "semantic_scholar",
      "role": "Optional citation discovery; log actual coverage and interruptions"
    }
  ]
}
```

Record database, query ID and full effective syntax/filters, start and completion timestamps, reported count, retrieved identifiers and their unique count, page or cursor progress and terminal status. Save each completed page before the next request. Resume idempotently and respect provider retry/rate-limit signals. In PubMed, split queries that cannot be completely paged within the ESearch limit by inclusive disjoint date intervals and reconcile the partitions and unique IDs. Europe PMC cursor retrieval and Crossref exact DOI requests require no account. Preserve the effective source-specific filters and returned metadata; do not infer missing abstracts or reference links. A missing credential, failed query, timed-out result or interrupted cursor run is incomplete, not evidence that there were no more records. For each incomplete query report count retrieved and the cause. The wider review can progress in parallel, but stage closure requires completion of the relevant queries. [NCBI E-utilities reference](https://www.ncbi.nlm.nih.gov/books/NBK25499/) · [OpenAlex authentication](https://help.openalex.org/api/authentication/) · [OpenAlex paging](https://help.openalex.org/api/paging/)

### Citation traversal

Start with SRC-001 and SRC-002 as seeds, then traverse each included publication. For a backwards run record the bibliography source and version, date, service and examined or unavailable links. For a forwards run record the cited publication identifier, service, date and completeness of the result. For each candidate store the seed, lookup direction, service/date, and any additional discovery paths. Apply the same cutoff and screening procedure. Repeat the two directions for newly included studies in the active stage until one complete pass adds no new eligible study in scope. A pass cannot be called complete when it still has material unresolved eligibility or access questions that could change the stopping result. Queue discoveries from later stages with their original path and present status.

## Record identity and deduplication

| Unit | Required traceability |
| --- | --- |
| Discovery record | Original database or citation identifier, query, date or traversal path, and the retained/rejected match. Preserve multiple paths even when deduplicated. |
| Publication | Stable SRC for an included card, exact citation and persistent DOI or URL, version, peer-review and access status, and relationships to preprints, journal articles, corrections and overlapping reports. |
| Study | Coordinator-assigned identifier for a distinct experiment or empirical study. Relate all reports on the same material and note the supporting methods, sample labels or dates. |
| Observation series | Coordinator-assigned identifier for measurements or observations sharing a unit and design, with its own evidence locations, material, timing, endpoint and comparator. A series may be cross-sectional rather than longitudinal. |

Normalise DOI case and resolver prefixes, then match other durable identifiers. Normalised title, authors and year are a cue for manual examination rather than an automatic merge. Related versions and corrections retain bibliographic traceability. Extract the most complete eligible version, note meaningful changes, and count the same experiment or shared observations once. Keep conflicting evidence from linked reports visible. Assign stable identifiers centrally and do not recycle them for deferred or excluded records.

## Screening and adjudication

1. Calibrate using [the 20-record plan](calibration.md). Both screeners receive the same criteria, bibliographic metadata and, for full-text assessment, the same version and supplements where accessible.
2. Independently screen routine title/abstract batches of 50. Record `advance`, `exclude`, or `unclear` and the system family or provisional stage. When evidence is insufficient, carry the record forward.
3. Independently review full texts in batches of five. Record `include`, `exclude`, `defer`, or `unclear`, evidence supporting the decision, and a distinct access state `accessible`, `partially-accessible`, or `awaiting-access`. Check the publisher, PMC, institutional repositories, author versions and public supplements before declaring material unavailable. Keep requests and access attempts with dates and outcomes. A potentially relevant record awaiting access is not a scientific exclusion.
4. Save each reviewer's decision privately and timestamp it before comparing decisions. On disagreement record both initial votes, the disputed rule or evidence location, and the coordinator's rationale. If unresolved, preserve uncertainty and schedule a specific next check. Do not erase earlier assessments after re-screening.
5. For exclusions record one principal reason and a short justification. Use `out-of-date`, `ineligible-publication-type`, `no-original-empirical-data`, `system-out-of-scope`, or `no-eligible-observation` as applicable. A confirmed duplicate is a reconciliation outcome, not a second scientific exclusion. Deferring a system and failing to access the full text are distinct outcomes.

## Extraction and scientific verification

Use the [source card](templates/source-card.md), [observation record](templates/observation.md), and [screening record](templates/screening.md) models. Each source card answers the six questions in [S1](../manuscript/supplements/S1.md), with citations to the relevant evidence for each substantive answer.

1. What was present at the start?
2. How did a recognisable granule form?
3. What kept the object together?
4. Which property persisted, and for how long?
5. What can be traced through breakup?
6. Which observation would distinguish the remaining explanations?

For non-granular systems, apply the same questions to the relevant aggregate without changing their meaning. Always distinguish direct measurement from the authors' explanation and the review's interpretation. For example, visual layering is structural evidence, not a mechanical cohesion measurement. A population's size distribution can show temporal change, not the identity of an individual particle. A spatial profile or dark shift in an intact object can measure local function, not continuity through breakup. For Q6 label a proposed observation as such and cite the evidence or gaps that motivate it.

For each observation series give the system, starting material and conditions, endpoint and original units with any normalisation or transformations, sampling/experimental/parent units, number of parents, fragments and biological and technical replicates, design and comparator, exact evidence locations, lineage and event history, time points/intervals and gaps, measurement uncertainty and study limitations. Use `not reported`, `unclear`, `unavailable`, and `not applicable` deliberately. Respectively these mean omission from inspected materials, ambiguous or conflicting reporting, material not accessible, and a field not meaningful to the design. `Explicitly absent` and positive findings require a locatable observation or source statement and are not synonyms for `not reported`. Record repository identifiers, file formats, timestamps, eligibility for reuse and rights separately from manuscript access. Keep full-text working copies in ignored `work/` and redistribute only permitted inputs.

A second agent verifies each included card by opening the primary publication and the cited figures, tables or supplementary items, checking the observation and unit, timing, number-independent-replication distinction, interpretation limits and evidence location against the extraction. Record the version and items actually opened, reviewer identity, date, disagreements, corrections and unresolved limits. Metadata retrieval, automated checks and checking an abstract are not independent scientific verification.

## Evidence table and reporting

Use one row per distinct observation series, not per discovered record, paper, panel or repeated measurement. Keep shape, growth, respiration, oxygen concentration, oxygen production and other functions separate, even when they were measured on the same material. Preserve original units and record any conversion and assumptions. For v0.4 record separately whether a time series can be reconstructed and whether it enables a within-parent comparison of retained structure against matched rearranged material. A fit-ready series needs interpretable timestamps, measurements, units and provenance. The within-parent test also needs identifiable parent and fragment material, measured baseline and comparable post-event trajectories, adequate temporal resolution, and a comparator with interpretable matching and retained/rearranged structure. Specify an analysis threshold, sustained duration and cadence appropriate to each dataset before analysing it. The model's 0.80 is illustrative, not an inclusion or recovery criterion.

Release S2 reports counts with units for discovery records, publications, included studies and observation series, with reconciliation between retrieval, duplicate merging, screening, access holds, inclusion and deferral. It reports exact temporal gaps, measurement limitations, and negative or contrary evidence as well as supporting evidence. If appropriate evidence is not found, bound that statement by the screened corpus, date cutoff and coverage. Show unfinished broader groups explicitly. For persistence and recovery, use measured same-object trajectories and uncertainty, not later resemblance, unpaired groups or late endpoints alone.

## Amendments

Record date, editor, prior version, change, reason, impacted search/query IDs and records requiring retrieval or re-screening, and resolution. A draft can be revised during calibration while keeping prior decisions. Post-freeze changes require an explicit amendment and reassessment of affected records. Do not change the shared date cutoff retroactively to accommodate a later retrieval.

| Date | State or change | Reason and impact |
| --- | --- | --- |
| 2026-12-02 | Draft created | Calibrate definitions and query coverage before a frozen version and formal cutoff are recorded. No formal cohort affected. |
| 2026-12-02 | Added draft discovery variants | The curated set prompted explicit cryoconite, microalgae–bacteria, breakage, re-growth and stratification alternatives. Test these variants during calibration. No formal cohort affected. |

## Amendment: account-free sources (2026-12-02)

The user cannot create an OpenAlex account and approved PubMed + Europe PMC + Crossref, with Semantic Scholar optional. All draft OpenAlex queries are replaced by Europe PMC title/abstract counterparts before formal search. Re-run known-item recovery calibration for all 20 specimens. No formal candidate decisions require reversal because formal retrieval has not started. Crossref supplements exact DOI metadata and bibliography discovery; it does not substitute a claimed complete independent abstract corpus. Citation-service coverage limitations remain reportable. The common cutoff remains unset until formal search begins.

## Calibration query amendment (2026-12-02)

Known-item recovery round 1 missed CAL-007 in the v0.3 PubMed family and CAL-005/006 in the Europe PMC aggregate family. Added explicit pink-berry terminology to PubMed and changed Europe PMC multiword wildcard phrases to explicit Boolean term groups, including the broader families. These changes increase recall and require repeat known-item recovery before freezing. No formal cohort has been retrieved. Preserve both recovery rounds in the calibration audit.

## Freeze decision and classification clarifications

The coordinator compared saved independent reviews A and B on 2026-12-02: 20/20 title/abstract decisions and 5/5 full-text decisions agreed. Both retain CAL-019 as unclear and advance it to full text; this is a shared reproducible uncertainty rule, not an inclusion. Surface-grown colony biofilms with documented attachment/film organisation belong to v0.3.1; other colonies are classified by their observed organisation under v0.3.2. Comparators receive their own system classification, even within one publication. A discrete phototrophic body may be anoxygenic or organomineral. See [calibration adjudication](calibration.md) and [query recovery](query-calibration.md). All later protocol amendments must retain this revision and identify affected records.
