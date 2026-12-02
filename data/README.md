# Input catalogue

The [formation](../research/SRC-001.md) and [oxygen-function](../research/SRC-002.md) records link to the original publications for access and reuse terms. This edition redistributes no third-party measurements or images.

The bundled [model](../simulations/recovery.py) provides all numerical inputs. Its SHA-256 over UTF-8 source with LF endings is `536f4931054860f48f7ab97257aa9286f937b968498d0af9e377e421dc435f6e`. The deterministic baseline has six trajectories and uses no seed. [Parameters and units](../simulations/README.md).

The build writes the derived table to `build/data/derived/recovery.csv`. Its columns identify mechanism, material, elapsed model steps and activity as a fraction of parent activity. The release manifest records byte-level checksums for this table and the bundled inputs.

`inputs.json` declares every bundled source input, provenance and reuse conditions; packaging adds their byte-level SHA-256 values to `INPUTS.json`. `SHA256SUMS` covers the complete output package. No third-party full texts are bundled. Downloads belong in ignored `work/`; publicly redistributed search metadata must receive an explicit provenance/reuse declaration before entering the local publication dataset.

The approved evidence table and review counts are derived from `research/records.md` into `build/data/derived/evidence.csv`, `evidence.md` and `review-counts.json`. The full CSV is split into linked tables for printing. Counts distinguish candidate records, publications, studies and observation series, and distinguish pending from approved evidence.
