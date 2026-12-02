# Fragment recovery model

Run from the repository root with Python 3 and its standard library.

```sh
python simulations/recovery.py --steps 24
```

The CSV gives one trajectory for a tracked fragment and one for matched rearranged material under each explanation in [Supplement S1](../manuscript/supplements/S1.md). Step zero is the first measurement after breakup. Activity is expressed as a fraction of the parent's biomass-normalised activity. Steps have arbitrary duration.

Each trajectory follows `A(t) = 1 - (1 - A₀) exp(-t/τ)`. Carryover starts both materials at 0.95. The other cases start at 0.20. Retained organisation gives the fragment a shorter recovery time constant than the comparison material (2 versus 8 steps). Environmental reassembly gives both materials 8 steps. These parameters encode the proposed explanations and have no empirical fit.

At a threshold of 0.80, carryover already qualifies at step zero. With retained organisation the fragment first crosses at step 3 and the comparison material at step 12. Under environmental reassembly both cross at step 12. All trajectories approach 1, so a late observation alone loses the distinction. The model assumes smooth recovery and complete tracking. Apply the empirical criteria in S1 when interpreting measurements with gaps or noise.
