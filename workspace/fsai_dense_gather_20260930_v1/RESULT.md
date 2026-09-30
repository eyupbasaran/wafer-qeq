# Same-factor dense gather: a bounded host implementation result

**Share with caveats.** A single completed, matched host campaign produced324
accepted endpoints. Replacing repeated CSR submatrix extraction by a paid dense
gather preserved every saved FP32 solver trace and arithmetic scalar, and reduced
whole-sequence instrumented host cost versus matched Jacobi on both exposed cases.
This is not a demonstrated novel preconditioner, native speedup or ready paper.

## Complete comparisons

All costs below are seconds for the full20-frame Water3000 or16-frame CHO105
sequence, including first-factor construction, input checks, ordering, operator
setup, prediction and solve. Three repeats reset history and factor; no best-repeat
selection. Evidence writing is outside this method bracket and reported below.

| Case | Repeat | Jacobi-cubic | Original fixed FSAI-cubic | Dense-gather fixed FSAI-cubic |
|---|---:|---:|---:|---:|
| Water3000 | 0 | 3.648940 | 3.385920 | 3.105519 |
| Water3000 | 1 | 3.693137 | 3.376853 | 3.129921 |
| Water3000 | 2 | 3.675167 | 3.408671 | 3.130148 |
| CHO105 | 0 | 0.082186 | 0.080448 | 0.071661 |
| CHO105 | 1 | 0.081439 | 0.080497 | 0.073515 |
| CHO105 | 2 | 0.081009 | 0.081116 | 0.072360 |

| Candidate versus matched baseline | Reduction of medians | All paired faster | Ranges separated | Original >=10% robust gate |
|---|---:|---|---|---|
| Water dense gather / Jacobi | 14.835949% | yes | yes | PASS |
| Water dense gather / original FSAI | 7.560684% | yes | yes | FAIL |
| CHO dense gather / Jacobi | 11.147935% | yes | yes | PASS |
| CHO dense gather / original FSAI | 10.107830% | yes | yes | PASS |

The criterion is a reduction of medians>=10%, all three matched totals faster,
and slowest candidate faster than fastest baseline. It is NOT a requirement that
every paired saving exceed10%: CHO/Jacobi's three savings are12.805878%,9.730560%,
10.676305%. Water/Jacobi's are14.892584%,15.250353%,14.829773%. Preserve that exact
distinction. Three repeats do not establish a confidence interval or portability.

## What actually changed

Only local-matrix extraction changed. The builder allocates/fills one dense FP64
copy and gathers each same small local matrix. Graph, ordering, SciPy Cholesky,
cho_solve, residual/normalization checks and final FP32 cast remain unchanged.
All36 exposed frame factors match the original FP64/FP32 arrays and diagnostics
byte-for-byte in a separate qualification. Six synthetic qualification cases and
six campaign/audit unit tests pass; no real-data parameter sweep was performed.

First-factor build costs on water changed from0.410604/0.398517/0.405978 seconds
to0.152551/0.152756/0.150219. On CHO they changed from0.012596/0.013140/0.013288
to0.004589/0.004538/0.004594. The whole-method comparison, not those isolated
numbers, determines the gates. The arithmetic work reduction comes from the
already-known FSAI+cubic combination: per water sequence Jacobi776H versus
FSAI188H+296 factor products; per CHO sequence351H versus69H+104 factor products.
Dense gather changes none of these counts and introduces no new solver method.

The dense temporary is72,000,000 bytes for water and88,200 bytes for CHO, in
addition to sparse inputs, factors, local arrays and runtime memory. Allocation,
fill and release are inside factor_build. Its O(N^2) host storage is a material
tradeoff and is NOT a WSE/PE-memory solution. Sampled campaign RSS97,869,824 bytes
is NOT a true peak measurement; a one-second sampler can miss the dense lifetime.

## Numerical evidence and measurement scope

All324 endpoints independently pass original-H32 projected residual<=1e-6,
max charge error<=1e-6 and scaled neutrality<=2^-24; reference gates<=1e-11.
Each new trace field and arithmetic scalar/count/history matches its previously
accepted, fully host-replayed E1/E2 counterpart. All factor arrays match too.
This transfers the earlier same-author full recurrence evidence; it is NOT a
new independent full-recurrence implementation, external reproduction or native
readback. Sources, inputs, captures and outputs are hash-bound.

Same-process three-arm Latin rotation: [J,O,D], [O,D,J], [D,J,O], first water then
CHO. Each arm owns its history and constructs its factor anew each repeat. CPU
environment is single-threaded; per-block wall/CPU/start-end RSS are saved. No
CPU affinity, thermal/frequency pinning, or attribution of environmental causes.
Do not compare these absolute times with older campaign clocks: all historical
sources remain preserved and their original failed gates remain failed.

Candidate orchestration:48.287047 seconds; process CPU47.218750 seconds.
Disjoint method sum31.258508 seconds, evidence serialization15.815993 seconds,
and remaining orchestration1.212546 seconds. Supervisor wall48.763480 seconds.
These are instrumented host-model costs, not production CPU benchmarks, all-PE
timing, host-to-return native latency or simulated device cycles. The baseline
is the strongest preserved Jacobi configuration of this recurrence, NOT the
fastest possible CPU QEq solver/library.

## Preserved operational failures

The first campaign attempt stopped BEFORE the first solve because C: had only
3,648,692,224 bytes free, below the unchanged4GiB floor. Zero scientific records
were produced. After explicit filesystem permission and a fresh preflight, the
identical frozen candidate ran once with evidence on D:. Input loading remained
on C: in every arm. This storage-only change affects separately recorded evidence
I/O and is disclosed; it is not a hidden numerical or primary timing change.
No files were deleted or moved and no safety limit was reduced.

The first saved-output auditor hit a duplicate `candidate` field during summary
assembly. That failed capture is preserved. A new version changes only the label
to `candidate_arm`, adds repair source binding and passes a complete-dictionary
regression test. The full saved-output audit then passes. No solver was rerun.
A separate stdlib Decimal verifier checks all324 raw cost records and four gates.

## Contribution decision

There IS a concrete positive host implementation finding: an exact same-factor
construction change can turn the prespecified total-cost gate positive on these
two exposed replay sequences. This strengthens the evidence that construction
implementation, not only H count, matters when assessing reuse amortization.

It does not by itself meet the requested publishable-new-contribution goal.
Dense gather is conventional; unseen chemistry/trajectory evaluation, stronger
production CPU controls, native factor memory fit and matched native complete
controls remain unresolved. The full-size accurate SDK two-H control remains
faster than custom dense/sparse controls. Native CHO's5.8279% accurate-control
saving remains separate and case-specific. No full-size native speedup or
publication guarantee is claimed. Future work should test a prespecified
time/memory-aware construction policy against strong implementations on unseen
sequences; neither that policy nor its generalization is established here.

## Files and reproducibility

See PROTOCOL.md and the storage-only amendment in
`../fsai_dense_gather_storage_20260930_v2/`. All raw new arrays, records, captures,
sources and failure evidence are archived in the companion private GitHub Release.
Git keeps the reviewable source/JSON layer and full SHA-256 inventory, not hundreds
of MB of duplicate NPZ blobs. Earlier input/reference/trace dependencies retain
their existing E1/E2 Release identities; see the published dependency guide.
The bounded campaign source deliberately refuses execution after its historical
admission deadline; audit/reproduction limitations are not bypassed by editing
the frozen source. A future run needs fresh explicit authorization and namespace.
