# LIFE · What persists when a photogranule breaks?

Edition v0.2 compiles the existing study of shape, oxygen activity and fragment recovery. Read the [paper](manuscript/granule-history.md) followed by [methodological supplement S1](manuscript/supplements/S1.md). The [evidence catalogue](research/README.md) connects each observation to a source figure. The [first figure](figures/FIG-001.md), [simulation](simulations/README.md) and [input catalogue](data/README.md) document the illustrative comparison.

## Build a reading copy

Use a Git checkout, Python 3.12 or later and the dependencies below. For PDF output install Chrome, Chromium or Edge, or set `LIFE_BROWSER` to its executable. Run these commands from the repository root on Windows or Linux.

```sh
python -m pip install -r requirements.txt
python build.py --check
python build.py
python build.py --pdf
python build.py --package
```

Open `build/paper.html` offline, keeping the build tree together. The same directory contains assembled Markdown, the illustrated paper and standalone S1 PDFs after a PDF build. Run `python build.py` to regenerate the figure as SVG and PNG along with its input CSV. Preview stamps identify working-copy builds. Packaging requires a clean commit. It verifies checksums and Markdown links after extraction before placing two PDFs and the complete ZIP in `dist/v0.2/`.

## Editions and research programme

| Edition | Scope and completion criterion |
| --- | --- |
| v0.1 | Original manuscript, S1 and six recovery trajectories. Read the retained branch with `git switch version/v0.1`. |
| v0.2 | Illustrated publication, two primary source records, validated offline package and CI previews. |
| v0.3 | Follow references and citing papers and search PubMed and OpenAlex for formation, fragmentation, regrowth and oxygen activity. Log queries, dates, exclusions and cutoff. Complete S1 cards and tabulate parent identity, breakup, fragment identity, function, sampling interval and underlying data. |
| v0.4 | Reanalyse eligible paired records and simulate delayed first readings, sparse sampling and error. Report which explanations each schedule distinguishes. Report an empty eligible set with its search scope, separately from simulations. |
| v0.5 | Integrate supporting and conflicting evidence for each verdict. Specify a prospective within-parent comparison, first-observation and lost-track scoring, and what observation would change each verdict. |

Start each edition from integrated main on `version/vX.Y`. For a research contribution add a source card and update a claim or open question. Pushes to edition branches and pull requests build Windows and Linux previews. Download and extract the workflow artifact to inspect HTML and PDF pagination.

After review, merge the edition with a merge commit and retain its branch. Tag that commit with the matching edition. The release workflow checks the tag, main ancestry and retained second parent, then builds and verifies the entire package before publishing the assets from a draft. Remote publication requires the intended origin and repository identity check.

## Licence

Public domain. Everything written for this project (text, data and code) is dedicated to the public domain under [CC0 1.0](LICENSE): no rights are claimed, and anyone may copy, change and use it for any purpose without asking. Third-party material keeps its own licence; it is listed in [`CREDITS.md`](CREDITS.md) and marked file by file in [`REUSE.toml`](REUSE.toml).

If you think I deserve a contribution, please put my name somewhere in credits list. That should warm my heart <3
