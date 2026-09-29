# Full-water structural census passes; native integration remains

12 September 2026. The full 3,000-row frame-997 matrix was counted locally and
independently recounted. Both processes completed normally. This unit ran no
SpMV, solver, compiler, simulator or VM operation. It preserves the previous
native sqrt exact-bit failure and all prior artifacts.

## Verified structure

| Quantity | Frame-997 result |
|---|---:|
| Matrix dimension / stored entries | 3,000 / 1,259,670 |
| PE rectangle | 40 columns × 25 rows |
| Matrix block / owned vector entries per PE | 120 × 75 / 3 |
| Minimum / maximum block entries | 579 / 2,165 |
| Minimum / maximum occupied rows per block | 90 / 120 |
| Minimum / maximum occupied columns per block | 65 / 75 |
| Maximum entries in one global row | 448 |
| Maximum entries in one block column | 55 |
| Empty blocks | 0 |
| Uniform matrix-entry allocation utilization | 58.18% |

The separate per-row audit agrees exactly with all block, local-row and
local-column arrays and all reported extrema. It also checks input identities,
canonical CSR, finite nonzero FP32 entries, positive diagonal, output closure,
memory arithmetic and process receipts. Positive diagonal is not an SPD proof.
The older timestep-zero capacity of 2,213 entries is not reused.

Every block contains matrix entries, and at least 65 of its 75 columns are active.
Thus this ordering does not expose empty blocks to skip. This is a structural
observation, not a measured bottleneck or evidence that reordering will improve
latency. Uniform global allocation reserves 905,330 unused entry slots; that is
padding, not additional represented matrix entries.

## Memory and communication preparation

The source-aligned stock SpMV arrays with count arrays and separate row-TX
scratch cost 17,132 bytes/PE (16.73 KiB). A fresh full-solver allocation proposal,
including Kahan scratch, solver state and bounded endpoint observations, totals
24,000 bytes/PE (23.4375 KiB). The latter is a design ledger, not emitted memory.
It leaves 25,152 bytes of the assumed 49,152-byte low-memory budget for omitted
state and compiled overhead. Code, SDK internals, remaining state, descriptors,
stack and spills still need the actual compiled inventory; fit is unqualified.

The rectangular row-to-column ownership is a bijection over all 3,000 vector
words. Its three endpoint-disjoint phases send 496, 496 and 4 messages. Four owners
copy locally; 996 owners send and receive once. The packet has one tag and three
data words, totaling 3,984 application words, excluding SDK control traffic.
The model preserves the row-owned source across phases. Native liveness is not
established by this host coordinate check.

The old `(y,x)` square transfer does not implement this rectangle. The old tag
layout overlaps its kind field when y reaches 16. Fresh transport constants use
16 epoch bits, 6 kind bits and 10 physical-owner bits; Kahan extents become 75
gathered values, a 25-bit mask, 241 east words and 121 west words. The new generator
is under `transport_codegen/`; it produces layout-time parameters without a
1,000-entry runtime PE table. One generation completed to
`transport_codegen/generated-v1`. Fourteen synthetic test groups passed; a
readback of the actual generated branch tree checked all 1,000 owners, 3,000
phase roles and 3,000 lane mappings. Root also checked every generated member's
size and SHA-256 against its receipt. CSL compilation and integration remain
outstanding.

The proposed audit stores at most 201 q/Hq pairs plus a 32-word event slot per PE.
Sharding globally agreed events across 1,000 PEs accommodates the 804-event bound.
This requires coalesced checkpoint reasons, one common error exit, correctly
aggregated event fields and global Hq completion before committing a pair.
No old per-checkpoint prefix/directional histories are included in that budget.

## Numerical decision and critical assessment

The prospective integrated solver will use native arithmetic with independently
checked endpoint accuracy. Native online tolerances remain 5e-7 and 2^-24.
Offline gates remain represented-system projected eta <= 1e-6, maximum charge
error <= 1e-6 e against the checked q_kkt reference, and scaled neutrality <= 2^-24.
Absolute neutrality 1e-10 e is reported separately. Reference inputs remain
outside the native package. This changes no previous result and introduces no
post-outcome ULP tolerance. See `INTEGRATION_DECISIONS.md` for the exact boundary.

This unit removes concrete rectangular-layout and capacity uncertainties. It
does not demonstrate a faster QEq solve, a new chemistry result, or a publishable
advantage. The first-safe protocol adds five synchronization collectives per
ordinary H and six per Kahan H; the Kahan carry crosses 40 column blocks. These
costs may erase algorithmic savings. They must be measured in the complete solve.

Next: implement the shared ordinary/Kahan resident module and bounded event ABI,
review its resources, then compile on the VM and qualify one complete cold
frame-997 solve. Do not resume unrelated scalar microbenchmarks or combine
192-row Hq timing with 8x8 scalar timing into a full-water estimate.

## Evidence

- Producer: `evidence-v1/result.json`, SHA-256
  `84e714a25622849deb3924872eb1f5e9036ed03a849174b9d34ec1a48e02a88e`.
- Independent audit: `review/evidence-v1/result.json`, SHA-256
  `bf0b798cefb4bffca6acd1ba23abf0e02894579df97997a939342f0b17cba98c`.
- Allocation proposal: `memory-v1/memory.json`, SHA-256
  `8de0262164343295dda4ba7d641a1868d2a30fdd42d5c5c8811148a78608b8b1`.
- Independent memory/policy review: `review/MEMORY_INTEGRATION_REVIEW.md`.
- Source/lifetime design: `source_review/DESIGN.md` and its source inventory.
- Sqrt/quality review: `numerics_review/RECOMMENDATION.md`.
- Generated transport: `transport_codegen/generated-v1/result.json`, SHA-256
  `25d0982a72246cba230e0a7d2b71bf8162f886ba5c1debb4e35129cd23501ffd`;
  test/readback evidence is in `transport_codegen/TEST_RESULT.json`.

Producer outer wall time 0.760243 s, CPU 0.65625 s; independent audit wall 2.101516 s,
CPU 1.96875 s. These are local structural-check costs, not scientific timing.
Six producer-model synthetic test groups and seven final independent-auditor
groups passed. Earlier synthetic versions are preserved. No actual matrix
census or independent actual-data audit was retried. VM state was not changed.
