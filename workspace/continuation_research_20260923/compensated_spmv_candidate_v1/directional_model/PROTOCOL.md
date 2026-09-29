# Frozen directional compensation feasibility gate

This local-only model is a precompile feasibility gate. It uses the unchanged
represented matrix, permutation and CPU q48/q54/q55, with the unchanged
screen_numerics.py thresholds and classifications. It never executes a compiler,
SDK, simulator, network operation or native solver.

The 40x25 geometry has 75 columns per block, 120 rows per row band and a
three-entry local input chunk. For output row r, y=floor(r/120); within every
column block, its own input columns are 3y,3y+1,3y+2. The north accumulator
visits higher columns in decreasing order. The south accumulator visits lower
columns in increasing order. Two fixed grouping variants assign the entire
own chunk to north or to south. The native arrival-dependent choice can vary
between PEs; these two globally uniform choices do not exhaust mixed choices.

Every product is separately rounded FP32. Each direction uses FP32 Neumaier
accumulation and retains its sum and correction. A fresh Neumaier accumulator
then consumes exactly sN,cN,sS,cS in that order and returns FP32(s+c) as the
one-word block partial. A fresh compensated owner accumulator merges all 40
block partials in increasing or decreasing block order, then returns FP32(s+c).
Zero-direction and zero-block contributions participate explicitly.

Thus there are exactly 2 own-chunk assignments x 2 owner orders x 3 unchanged
charges = 12 modeled products. Every term must occur in exactly one direction;
directional count tables must sum to independently reconstructed CSR row/block
counts. All intermediates must be normal finite FP32 values or zero. Reuse the
previously tested explicit-FP32 Neumaier primitive, pinned in model.py.

Apply the unchanged numerical screen to all 12 products. A failed product budget
or proxy/endpoint classification stops progression to full candidate compile;
there is no tuning, threshold adjustment or alternate candidate in this run.
Keep all individual outcomes, raw product words, hashes, source identities and
term-accounting data. A pass means only feasibility under these fixed host
groupings. Native task interleaving, possible fusion, train arrival order,
50x30 geometry, full solves and performance remain unqualified.

Source and protocol are frozen before the single bounded local run. Run offline
unit tests first, then one experiment under the existing 120-second watchdog.
Use fresh exclusive output directories; preserve every attempt.
