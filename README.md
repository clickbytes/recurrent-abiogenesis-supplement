# LIFE · What persists when a photogranule breaks?

Edition v0.3 is in preparation: the review protocol and retrieval/build infrastructure extend the published v0.2 study. The corpus is not closed and this working copy is not ready for release. Read the [paper](manuscript/granule-history.md), [methodological supplement S1](manuscript/supplements/S1.md) and [evidence supplement S2](manuscript/supplements/S2.md). The [evidence catalogue](research/README.md) connects observations to source figures; the [task ledger](research/tasks.md) records remaining milestones. The [first figure](figures/FIG-001.md), [simulation](simulations/README.md) and [input catalogue](data/README.md) document the illustrative comparison.

## Build a reading copy

Use a Git checkout, Python 3.12 or later and the dependencies below. For PDF output install Chrome, Chromium or Edge, or set `LIFE_BROWSER` to its executable. Run these commands from the repository root on Windows or Linux.

```sh
python -m pip install -r requirements.txt
python build.py --check
python build.py
python build.py --pdf
python build.py --package
```

Open `build/paper.html` offline, keeping the build tree together. The same directory contains assembled Markdown, the illustrated paper and standalone S1 and S2 PDFs after a PDF build. The build regenerates the figure, model CSV, approved evidence CSV, split evidence tables and review counts from local inputs; it makes no network requests. Preview stamps identify working-copy builds. Packaging requires a clean commit and closed scientific review. It checks declared input provenance, checksums, Markdown links and HTML anchors after extraction before placing three PDFs and the ZIP in `dist/v0.3/`. Failed rendering or finalization preserves the previous build. A cleanup warning after successful finalization does not invalidate the new output.

## Review workflow

Follow [AGENTS.md](AGENTS.md), [PROTO-001](research/PROTO-001.md) and the [calibration record](research/calibration.md). Revision 1 completed independent calibration and known-item recovery before formal retrieval started on 2026-12-02, the common publication cutoff. PubMed and Europe PMC are the core account-free services; Crossref enriches exact DOI metadata and references. Keep downloaded full texts, abstracts and private checkpoints under ignored `work/`.

```sh
python literature.py --protocol research/PROTO-001.md --stage v0.3 --dry-run
python literature.py --protocol research/PROTO-001.md --stage v0.3 --metadata
python literature.py --protocol research/PROTO-001.md --stage v0.3 --metadata --resume
python -m unittest discover -s tests -v
```

Use `python literature.py --help` for retrieval output, cutoff and resume options. The adapter records exact queries, fields, counts, partition/cursor progress and interruption reasons. Retrieval does not approve inclusions. Deduplicate persistent identifiers, preserve discovery paths, allocate stable candidate IDs and record independent screening and extraction in the [Markdown register](research/records.md). Only approved observation series enter the generated evidence table; pending and contextual observations remain distinguishable in the register. A partial table does not imply review closure or absence of eligible evidence elsewhere.

## Editions and research programme

| Edition | Scope and completion criterion |
| --- | --- |
| v0.1 | Original manuscript, S1 and six recovery trajectories. Read the retained branch with `git switch version/v0.1`. |
| v0.2 | Illustrated publication, two primary source records, validated offline package and CI previews. |
| v0.3 | Close searches and assessment for discrete photogranules and other phototrophic aggregates, verify source cards and observation tables, and report broader queues. |
| v0.3.1 | Attached biofilms, microbial mats, streamers and derived fragments; assess continuity and function. |
| v0.3.2 | Remaining microbial aggregates including flocs, aerobic/anaerobic granules, fungal pellets and colonies; reconcile the complete review map. |
| v0.4 | Reanalyse eligible paired records and simulate delayed first readings, sparse sampling and error. Report which explanations each schedule distinguishes. Report an empty eligible set with its search scope, separately from simulations. |
| v0.5 | Integrate supporting and conflicting evidence for each verdict. Specify a prospective within-parent comparison, first-observation and lost-track scoring, and what observation would change each verdict. |

Start each edition from integrated main on `version/vX.Y` or `version/vX.Y.Z`. Preserve source, claim and question identifiers across stages. For a research contribution add a source card and update a claim or open question. Pushes to edition branches and pull requests build Windows and Linux previews. Download and extract the workflow artifact to inspect HTML and PDF pagination.

After review, merge the edition with a merge commit and retain its branch. Tag that commit with the matching edition. The release workflow checks the tag, main ancestry and retained second parent, then builds and verifies the entire package before publishing the assets from a draft. Remote publication requires the intended origin and repository identity check.
