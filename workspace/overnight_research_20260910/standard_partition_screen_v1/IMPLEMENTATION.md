# Fixed standard partition screen: offline implementation

No actual METIS partition or solver has been executed by these preparation files.
The frozen graph is ready for independent review. Parent-owned remote execution
still requires the isolated software, tiny qualification and process-budget gates.

## Files and runner boundary

Copy only `partition_case.py`, `partition_common.py`, the frozen
`host/evidence-v1/{manifest.json,graph.npz}`, and the parent-owned software manifest
and wheel into the fresh operation namespace. The runner extracts the authenticated
wheel into `deps` alongside `software-manifest.json`. The module neither installs
nor downloads anything. Invoke Python with `-B`; dependency bytecode writes are
rejected. Graph preparation and its NumPy/SciPy tests remain local.

Tiny qualification CLI:

```text
python -B partition_case.py --software-manifest software-manifest.json --tiny-qualification --output tiny-output
```

This makes exactly three fixed calls on one connected six-vertex graph: seed0
unweighted CUT, unit-size VOL, and strength-weighted CUT. The parent applies the
approved 30-second process limit. Any failed call stops tiny qualification.
There are no source graph arguments or source partition calls in this operation.

Source-case CLI, once per each of the six listed case IDs:

```text
python -B partition_case.py --manifest manifest.json --graph graph.npz --software-manifest software-manifest.json --case-id unweighted_cut_seed0 --output case-output
```

The other IDs are `unweighted_cut_seed1`, `unweighted_vol_seed0`,
`unweighted_vol_seed1`, `strength_cut_seed0`, `strength_cut_seed1`, in that order.
One source case makes at most one native call. Original returned labels are saved
before validity/objective/cardinality checks. Success is `PASS_PARTITION_CASE`;
an objective-verified unequal partition is `CARDINALITY_INELIGIBLE`. Both return
0 and contain `original_labels` plus `objective_match=true`. Other failures return
2 and block further parent-controlled cases. No repair, seed replacement or retry
is implemented. The process creates an exclusive top-level output and an exclusive
`case` child; preexisting output paths are never reused.

The parent enforces 120 seconds and the sampled memory/output limits per source
process, and one shared 900-second partition-plus-later-solver ledger. Report both
native-call duration and full subprocess wall time; use the latter for the shared
resource ledger. Internal timing cannot interrupt a stuck native C call. This
module does not grant another 900-second budget for local solves.

## Exact API and objective semantics

The current hosted documentation shows a `vsize` keyword, while the authenticated
2025.2.2 wheel and tagged Python interface omit it. The pinned C++ wrapper passes
null for `vsize`; bundled METIS uses unit sizes for VOL in that case. The module
therefore omits this keyword and checks the returned volume independently. It
retains unit vertex sizes explicitly in graph metadata. `GraphPartition.edge_cuts`
contains the selected objective value even when the requested objective is VOL.
[Tagged Python API](https://github.com/inducer/pymetis/blob/v2025.2.2/pymetis/__init__.py),
[native wrapper](https://github.com/inducer/pymetis/blob/v2025.2.2/src/wrapper/wrapper.cpp),
[unit-size initialization](https://github.com/inducer/pymetis/blob/v2025.2.2/src/metis/libmetis/graph.c).

`CSRAdjacency` avoids the deprecated direct-keyword path. Every integer input is
range-checked and copied losslessly to `zero_copy_dtype()`; native and canonical
input hashes are checked after the call. `recursive=False` fixes k-way mode even
for tiny graphs. `tpwgts=None` selects equal native target weights and avoids a
Python-list normalization path. No integer edge weights are passed to the
unweighted CUT or VOL calls.

All 40 raw option entries and named entries are saved before/after. Unspecified
entries remain `-1` default sentinels. Effective k-way controls are recorded
separately from the tagged `SetupCtrl` implementation: METISRB initialization,
GREEDY refinement, SHEM coarsening, and the requested seed, cuts, iterations,
balance and connectivity settings. They are not inferred from observed solver
performance. [Pinned default resolution](https://github.com/inducer/pymetis/blob/v2025.2.2/src/metis/libmetis/options.c).

Independent objective verification counts undirected cut once, weighted cut once,
and unit-size volume as distinct foreign owner labels per vertex. A second count
of unique inbound vertex IDs per receiving owner must equal total volume.
Numerical coefficients, chi, RHS, q-reference and solver outcomes are absent
from the graph payload. The full matrix is neither densified nor sparsified.

## Prepared graph and remaining limits

The exact source SHA remains
`7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`.
Graph SHA is `926e168e53080e1e448683dedae9365efeb239952ac65848c4b0b1cceca3fefa`
(2,567,922 bytes). Manifest SHA is
`0d40a809293d9a0a862dfd3bcbedaf6eed6ae76eeeb7c7090efc1bff0836e2e0`.
There are 1,256,866 directed off-diagonal edges; integer weights lie in 1..1024
and sum to 61,611,602 over both directions. The source file was rehashed after
preparation. Building the graph took approximately 1.12 local seconds.

These are preparation facts. METIS ABI import, runtime behavior, exact-three
eligibility, objective agreement and source partitions are still unobserved.
There is no solver, device-speed, memory-fit, chemical-validity or novelty claim.
