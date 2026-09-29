# Directional Kahan-local / Neumaier-owner feasibility screen

One local host model, not a native emulator. Reuse the pinned represented H32,
permutation, CPU-control q48/q54/q55 and unchanged numerical auditor. No solver
trajectory, source-data generation, compiler, simulator or network operation.

Keep the prior 40x25 directional grouping: 120 rows per band, 75 columns per
block, own three-entry chunk at 3*y through 3*y+2. North consumes higher local
columns in descending order and south consumes lower columns in ascending
order. Assign each entire own chunk either north or south as two fixed globally
uniform variants. Owner block partials are merged ascending or descending.
These are four fixed associations, not all possible mixed native choices.

Each product is separately rounded FP32. Each direction uses standard Kahan:
y=fl32(x-c), t=fl32(s+y), c=fl32(fl32(t-s)-y), s=t. Its finish returns s alone.
Do not interpret Kahan c as a positive low component or add/subtract it at finish.
A fresh Neumaier accumulator consumes exactly (sN,sS), in that order, then
emits fl32(s+c) as the one-word block partial. The owner uses Neumaier on all
40 block partials and finishes with fl32(s+c). All arithmetic intermediates
must be normal finite FP32 or zero, under the already tested primitive contract.

Evaluate exactly three saved charges times two chunk assignments times two
owner orders: twelve products. Preserve raw products, per-array hashes, count
tables, all individual numerical metrics, unchanged thresholds and source/input
identities. Capture directional sums/corrections for q55 as diagnostics; stored
Kahan corrections are not inputs to the directional merge. Every matrix term
must belong to exactly one direction and one block.

The fixed online proxy and projected-product budget remain 5e-7. Independent
endpoint limits remain residual 1e-6, maximum charge error 1e-6 and scaled
neutrality 2^-24. No threshold/algorithm adjustment follows this run. A failed
case stops this candidate's feasibility screen; a pass supports only these
host associations. Device projection/norm decisions, compiler fusion, native
task interleaving, timing, 50x30 fit, complete solver behavior and novelty remain
unproven. No speed or accuracy prediction for the native candidate is made.

Run small arithmetic/coordinate tests first, then one actual screen with the
existing 120-second local watchdog and a 105-second cooperative cap. Use fresh
exclusive output paths; preserve every prior source and result.
