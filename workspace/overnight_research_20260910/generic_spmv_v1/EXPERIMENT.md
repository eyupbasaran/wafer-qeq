# Generic paired SpMV: first scale gate

## Question and frozen choice

Can one compact generic CSR/halo implementation compute both SpMV vectors
correctly on64 simulated PEs, with nonuniform peer groups and all12 bit-cut
phases active, using explicit packed metadata within the declared memory budget?

The case is fixed before device output: rows0..191 of the authenticated
water3000 source matrix, identity ownership, three rows per PE on8x8.
Preserve H[I,I] in FP64 for provenance, then round each retained coefficient
once to FP32 for device arithmetic and its numerical reference. This is an
algebraic diagnostic of a source-matrix slice, not a physical192-atom QEq
calculation, charge solution or convergence study. SpMV does not require an
SPD certificate.

The two input vectors are fixed binary-representable patterns:
s[g]=1+g/256 and t[g]=(-1)^g*(2+((37*g) mod257)/128).
No initial guess, outcome or tolerance is selected after inspecting device data.

## Independent input preview

There are7,180 CSR entries including192 diagonal entries,2,887 imported
paired values, and1,228 directed peer batches. Batch lengths are one entry
for280 messages, two for237, three for711. All12 phases are active.
Uniform per-PE capacities: CSR180, halo102, outgoing peers40, outgoing
entries75, incoming peers40. The source preview was reconstructed independently
from the authenticated FP64 source, before the fixture generator finished.

## Changed implementation and checks

Use compact outgoing peer descriptors, packed16-bit slots/IDs transported in
32-bit words, and incoming source intervals in ownership-index-sorted halos.
Return one final staged buffer, peer/halo bitmaps, phase counts, errors, and
four paired arithmetic results per row. No per-packet history is resident.
The first operation has one epoch and one entrypoint launch. It makes no
generic multi-epoch/reset claim.

Host qualification checks source indices, exact FP64 slice, explicit FP32
quantization, CSR order, ownership, reciprocal send/receive intervals, packing,
capacity/padding, phase roles and numerical references. Independent tests must
exercise corruption rejection and non-square wire-order conversion.

After successful source/host gates: one300-second-bounded compile and at most
one300-second-bounded simulator session in a new namespace. No blind retry.
Outer/bootstrap/SSH bounds and the absolute05:00UTC deadline also apply.
Preserve raw outputs before validation and all failure evidence.

## Decision after results

A pass would establish a larger generic communication/arithmetic correctness
case. It would not establish performance, full-water fit, chemical accuracy,
PCG correctness, physical-hardware behavior or publication novelty. Inspect
the actual compiled footprint and decide whether the full3000-row case is a
reasonable next bounded experiment under the same ABI.
