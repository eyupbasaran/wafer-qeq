# Input-specific naive-Hp subphase diagnostic

Source preview only. No compile, simulator, operational controller or reference
solve is authorized by this file. Use the original fixed3000-word q55 input
(word SHA91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa),
the exact existing40x25 complete-row matrix and the existing one-cold-call
standalone epoch1/mode0 protocol. This is a controlled naive-Hp product on q55,
not a replay of the observed first native solver Hp.

Parent: exact_gather_operator_v1/candidate-v1, manifest efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580.
Copy the complete_rows_naive body from strict_full_progress_source_v1's frozen
kernel, renaming only the function. Its separately rounded forward FP32 multiply
and add helpers already match the standalone parent's helpers exactly. Keep
all source coefficient/input validation, zero fill, exact-copy gather, replica
scan, owned echoes, counters and PRECHECK/READY/DONE consensus. The standalone
admission remains epoch1 rather than copying unrelated resident lifecycle code.

Record these eight local timestamps on every PE:

| Index | Location | Adjacent interval ending here |
|---|---|---|
|0|Immediately before matrix/input validation|Start of profile span|
|1|Immediately after validation|Matrix/input validation|
|2|READY callback, before zero fill|PRECHECK/READY plus local control/wait|
|3|After zero fill and inserting three owned words|Fill and owned insertion|
|4|Gather completion callback, before replica validation|Exact-gather execution/wait|
|5|After full replica scan and owned-echo checks|Replica/echo validation|
|6|After the three naive row products|Row arithmetic and its checks|
|7|Entry to DONE callback|DONE collective and local wait/control|

The local span excludes initial state reset and final DONE validation/unblock.
The old root READY-to-DONE timer remains present with its original boundaries.
Enable TSC before validation for the new first timestamp. Do not reset counters
between markers. One flat25-u16 array contains24 timestamp words and an8-bit
seen mask;3-u16 scratch makes56 extra declared bytes per PE. The added export
is50,000 logical bytes over1000 PEs, or100,000 bytes in the existing widened
uint32 SDK wire buffer, obtainable in one additional rectangular D2H call.
Emitted code, alignment and final memory fit require a new compiler check.

Interpret only adjacent differences on the same PE modulo2^48 and their
per-PE totals/distributions. Require all masks255, complete original status,
monotone unwrapped local clocks, and exact telescoping closure. No cross-PE
absolute synchronization or sum of phase maxima is assumed. A root-only view
can hide skew. The instrumentation perturbs control/arrival times; its overhead
is unmeasured, so this diagnoses broad components rather than establishing a
speedup or an uninstrumented critical path.

Future product qualification must compare all output words against an
independent forward-naive FP32 oracle on this exact matrix/q55. The previously
qualified Neumaier output hash is deliberately inapplicable. Preserve and
report any existing projected-product error; this operator diagnostic is not
an independently accepted solver endpoint. Full CSR initializer, protocol and
closed receipt/custody checks remain required before timing interpretation.

Prospective next decision: if row arithmetic is at least50% on slow PEs, test
chunk64 product materialization in the frequent naiveHp path while preserving
addition order and checks. If validation/fill dominates, evaluate a separately
labelled validation-amortization baseline. If communication dominates, stop
local arithmetic tuning. Require a later matched candidate to improve guarded
Hp cycles by at least20%, then startup-inclusive accepted-solve cycles by at
least10%, before expanding. These are engineering decision thresholds, not
statistical confidence statements or promised gains.

## Prior-art and contribution limit

Vector product chunks are established: the ISC2026 tagged PE kernel uses32-word
FMUL chunks followed by chunk sums. Our possible forward-association-preserving
version would be a stronger implementation baseline, not a new vectorization
method. The SDK describes DSDs as a mechanism for tensor operations in one
instruction. Removing repeated static validation is likewise an optimization
of our implementation, not a new QEq algorithm. The known2001 constrained-CG
recurrence also remains known. A paper still needs an accepted-solve advantage
under matched correctness/memory contracts and meaningful additional regimes.

- [ISC2026 tagged PE source](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/v1.0/src/csl/pe.csl)
- [Cerebras SDK DSD documentation](https://cerebras-sdk-docs-130.netlify.app/csl/language/dsds)
- [Gould-Hribar-Nocedal2001, Algorithm6.3](https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf)
