# Experiment 008: abstract WSE schedule-compiler foundation

This experiment implements a versioned logical multicast workload and
schedule IR, strict canonical codecs, an independent abstract semantic
verifier, verification against an externally hash-bound link/slot profile,
and an initial safe topology/profile lower-bound evaluator.

The frozen CHO105 regression imports 105 exact terminal sets and directed
trees, 14 horizontal causal epochs, and 6 vertical packed epochs. The importer
recomputes provenance from the supplied object and generic lowering must
reproduce all 11 legacy arrays byte-for-byte.

This is not a CSL/WSE image-legality verifier. Version 1 does not model colors,
router configuration, tasks, queues, DSRs, microthreads, buffers, terminal
slots, descriptor bytes, or storage liveness. See
`docs/compiler/WSE_SCHEDULE_IR_V1.md` for the precise evidence boundary.

M4 also remains a fixed 105-atom compatibility mechanism that stores global
vectors per PE. The production runtime must use compact neighbor-indexed
terminal deposition and bounded transit state.
