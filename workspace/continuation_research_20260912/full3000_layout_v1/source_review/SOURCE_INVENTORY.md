# Reviewed source inventory

12 September 2026. All paths below are relative to
`C:/Users/eyupa/Documents/Cerebras 2`. Full SHA-256 and byte counts for18 source
and contract files are preserved in [source_inventory.json](source_inventory.json).
This is a read-only review, not a port, compiler check or actual-input evaluation.

## Reusable mechanisms and their boundaries

| Source prefix / file | Inspected mechanism | Required integration work |
|---|---|---|
| overnight_research_20260910/sdk_baseline_v1/source/benchmarks/spmv-hypersparse/src/kernel.csl | Matrix buffers and parameterized ordinary SpMV import | Replace command-stream completion with resident solver callback; share matrix with Kahan path |
| Same prefix: src/layout.csl; src/hypersparse_spmv/layout.csl | Rectangular stationary grid, colors1..6, tasks10..20/24..26 and parity routes | Add common AR parameters, rectangular permutation constants and exact frame capacities |
| Same prefix: src/hypersparse_spmv/pe.csl | Ordinary north/south compute, physical resets, sparse owner trains and explicit WSE3 queues/UT2/3 | Preserve lifecycle in shared-mode module; ordinary association and variable-offset u16 row sends are not certified by this review |
| Same prefix: preprocess.py | CSC block encoding, compressed-row indices, native capacity definitions | Root independently validates actual frame997; earlier capacities cannot be copied |
| Same prefix: memory_usage.py | Named matrix/vector/partial-array subtotal | Add omitted scalar/descriptor/imported/code/stack/solver/observation allocations |
| continuation_research_20260911/native_kahan_hq_v2/source/benchmarks/spmv-hypersparse/src/kernel.csl | Square MP wrapper, task22 external-completion hook, PRECHECK/READY/Q_READY/DONE | Replace square swap with3 matching phases; replace per-call host inputs with current resident p/q |
| Same native prefix: hypersparse_spmv/pe.csl | Ordered gather/carry/return, helper snapshots, reset-complete and shared-buffer guards | Extents75/120/241/121, mask25 bits, nonoverlapping tag fields,40-stage carry, mode dispatcher |
| Same native prefix: third_party/cerebras_allreduce/{pe,layout}.csl | One-color SUM/MAX, teardown lock, root-clock hook, external completion | Keep exact module if supported; instantiate40x25 and test its new association/traffic |
| continuation_research_20260911/native_checkpoint_scalar_v1/source/kernel.csl | Explicit one-element add/mul, two-pass projection, scalar checks and saved SUM packets | Only3 row entries/PE; cache denominator; remove fixed8x8/47-word ABI; scalar sqrt contract remains failed |
| continuation_research_20260911/linear_q_v1/candidate/core.py | Cold initial paid checkpoint, constrained Jacobi PCG, both curvature guards, period16/cap200 and accept-before-cap | Resident state machine with explicit native arithmetic, not imported host iteration counts |
| Same candidate prefix: kahan_model.py | Canonical CSR-column Kahan1mul+4add/sub per entry, final-sum-only | Preserve order across ascending40 column blocks; no rounded block-sum reduction |

Important locators in pinned source versions:

- Fullwater ordinary PE: arrays195–227, explicit DSRs238–278,
  `compute_north_fn`601 / `compute_south_fn`632, physical reset completion693–745,
  horizontal row sends1306 onward, locally chosen directional association1547,
  `spmv`1843 and task bindings1874 onward.
- Native Kahan wrapper: `begin_transpose_phase`, `external_completion`,
  `native_q_ready`, `native_complete`, common-AR import and comptime8x8 assertions.
- Native Kahan PE: `reset_hq`1854, `gather_chunk`1875, `begin_carry`1887,
  `compute_block`1905, `begin_west_receive`1953, `commit_and_return`1966,
  `complete_hq`1987. Ordinary horizontal task bodies in this derivative were
  replaced by Kahan dispatch: simply enabling an old ordinary flag is insufficient.
- Common AR: declared resource contract near160–184, callback/teardown state
  machine, `allreduce`265, row/column route configuration837/888. It physically
  performs reductions in all columns;1,000-PE aggregate arithmetic is not999 adds.
- Scalar kernel: `div32`, `sqrt32`, `first_phase`, `second_phase`, `third_phase`,
  `final_scalars`. Its SDK sqrt was empirically one step below correctly rounded
  FP32 on the saved B numerator; the consequent eta discrepancy is not independent
  evidence of a division error.

## Source identities most likely to be reused

| Component | SHA-256 |
|---|---|
| Fullwater ordinary PE |1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472|
| Shared parity-route layout |b3f53a98479e28ef8a256e9fc6e6b793b174aa7e3905501726ca5353a06599df|
| Native Kahan wrapper |eab5ce3a357e4863aadd37f09f1066933039e6cf64071459d7bb789b68fd9b74|
| Native Kahan PE |f76c2e93bc265aed4e2050bbd12376e0e12035fe557e742515ee0cf21060b165|
| Common AR PE |9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3|
| Common AR layout |c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3|
| Scalar suffix kernel |c01464154bb032b7118fd796c4d1f4188f5931c8ea7cc5d64e6f91a982ff5148|
| Host projected solver core |0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a|

The SDK `<message_passing>`, `<memcpy>`, `<math>` implementations and compiler
lowering are not vendored in these inventories. Existing imports/API calls are
source precedents, not a complete SDK resource/liveness proof. Inspect those
dependencies and emitted allocation in the future authorized compile operation.
Do not substitute a similarly named allreduce2R1E module for the exact common AR.

## Remaining decision

The permutation and Kahan size/tag changes have a concrete source-level plan.
Current-frame matrix capacities, ordinary-H arithmetic choice, native scalar
contract, audit storage and total emitted fit remain separate unresolved gates.
Resolve them together for one integrated cold-frame solve; do not launch another
isolated timing comparison from this review.
