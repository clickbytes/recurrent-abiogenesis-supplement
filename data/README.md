# Input catalogue

The [formation](../research/SRC-001.md) and [oxygen-function](../research/SRC-002.md) records link to the original publications for access and reuse terms. This edition redistributes no third-party measurements or images.

The bundled [model](../simulations/recovery.py) provides all numerical inputs. Its SHA-256 over UTF-8 source with LF endings is `536f4931054860f48f7ab97257aa9286f937b968498d0af9e377e421dc435f6e`. The deterministic baseline has six trajectories and uses no seed. [Parameters and units](../simulations/README.md).

The build writes the derived table to `build/data/derived/recovery.csv`. Its columns identify mechanism, material, elapsed model steps and activity as a fraction of parent activity. The release manifest records byte-level checksums for this table and the bundled inputs.
