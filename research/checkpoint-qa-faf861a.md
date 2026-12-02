# Working checkpoint QA · faf861a

Checked 2026-12-02 by coordinator. This records a working checkpoint, not a release approval or completed scientific review.

Commit: `faf861aa1e86fd07f0dad5494f2ba9c15808e264`, branch `version/v0.3`.

## Cross-platform preview

[GitHub Actions run 46932828877](https://github.com/clickbytes/recurrent-abiogenesis-supplement/actions/runs/46932828877) completed successfully for both `ubuntu-latest` and `windows-latest`. Each job installed dependencies, ran the 53-test suite, validated sources and links, generated all three PDFs and uploaded its preview artifact. Job IDs: Linux `143646235046`, Windows `143646234714`.

The coordinator downloaded both preview archives through the GitHub connector, checked their SHA-256 against the service-reported digests and compared every file under `data/derived/` directly from the archives. Both file sets match and all five files are byte-identical across runners: `evidence.csv`, `evidence.html`, `evidence.md`, `recovery.csv` and `review-counts.json`. This covers the complete generated numerical/evidence output for this checkpoint, not a future revision.

| Preview artifact | ID | Verified archive SHA-256 |
| --- | --- | --- |
| LIFE-preview-ubuntu-latest | 15636120557 | `2aef00beead64859e5205edbdf84e348f20e967c3d9105204015558b9efe2766` |
| LIFE-preview-windows-latest | 15633949717 | `12955dd51e74fc6d776017b4dee6138135879ebce9c153297ee66506a5da8176` |

Common `recovery.csv` SHA-256: `3a1486719b22bbf5c1956bb5097772b2dbdd9cab37bc312c914b46ce06f05de3`. Common `evidence.csv` SHA-256: `6019648d9287759fa1b860048ce146a42b0989a9dcdecaafade2350de347ed32`. Archives are retained in ignored `work/ci-faf861a/`. Preview archives are not the release ZIP, whose scientific gate remains closed.

## Local visual inspection

The coordinator built the clean committed checkpoint with `python build.py --pdf`, rendered every page using PyMuPDF at 1.5 scale and inspected all pages in contact sheets. The S2 opening page and a dense function/units table (paper page 20) were additionally inspected as full-page images. Rendered images are kept in ignored `work/pdf-qa/faf861a/`.

| Artifact | Pages inspected | SHA-256 of locally inspected PDF |
| --- | ---: | --- |
| paper.pdf | 1–36 | `fc82db139c6f8490a55b6e1e0ce5cc9a88fd1e4ad8f9c40133393f00ef43aeca` |
| S1.pdf | 1–2 | `634e39d0d0524ddc6964bf061e15a66309be54612528f839a711ffeb7a943129` |
| S2.pdf | 1–32 | `23bd58e49fbc7870961faf67fcc8fe8cfcfe87e7776ec8a2f15caa69e0dfb2a9` |

No visible clipping, overlapping text, missing table continuation headers or missing page numbers was found. The figure, bibliography, long evidence tables and section transitions remained legible. Narrow identifier columns wrap IDs across lines but preserve their contents. These observations concern the listed local PDFs, not uninspected remote renderings or later revisions.

Scientific closure, remaining full-text access/verification, citation closure, the final package audit and final-commit release checks remain outstanding. No tag or release was created.
