# CHO105 resident SDK solve: independent admission plan

28 September 2026. Local review only. Root owns compilation and native execution.
This is a complete small-system engineering regression, not a substitute for the
3000-atom result, a speed comparison, or a publication claim.

## Frozen problem and cold method

- Use frame zero of the complete 105-atom exact LAMMPS QEq export. No submatrix,
  padding, synthetic replacement, or supplied checkpoint is admissible.
- Original atom order is tags 1 through 105. Dynamic ownership is three rows per
  PE, owner `5*y+x` on a 5-by-7 rectangle. The SDK matrix is genuinely 2-D: each
  PE stores the intersection of its 15-row block and its 21-column block.
- Authenticate both the trajectory archive and original raw frame. Independently
  reconstruct H from eta and every exported edge: accumulate distinct tags
  symmetrically; add twice self-tag values to the diagonal; do not deduplicate
  periodic-image edges. Read no saved source charges or predictor fields.
- Round reconstructed H and chi once to FP32. Check exact equality with the
  candidate's represented operator. B is `FP32(1/diag(H32))`; w=B. Transfer only
  chi[3] and B[3] per PE, shape `(7,5,6)` raw u32. q is initialized to zero inside
  the controller, which has one external `start` and no host numerical steering.
- Preserve 200-update/400-H caps, period-16 true checks, P2 projection, all charged
  H/conversion/setup boundaries, online tolerance 5e-7, and scaled neutrality
  2^-24. Plain CSL add/mul in this candidate is not automatically qualified by
  the previous DSR-constrained implementation.

## Local-only independent reference

Prepare an FP64 KKT reference of the exact represented H32/chi32, not the unrounded
LAMMPS operator. Its source file and output archive never enter the runtime
payload. Verify symmetry, finiteness, positive represented diagonal, KKT equation
and neutrality independently. A floating-point Cholesky/eigenvalue check may be
reported as a diagnostic, not an exact global SPD certificate.

The endpoint is the final terminal q. Accept only if its true original-order
projected residual is at most 1e-6, maximum error against the represented-operator
reference at most 1e-6, and scaled neutrality at most 2^-24. Use original-order
FP64/math.fsum accumulation independently of the candidate's transport and
arithmetic. A capped or error terminal is never relabeled a solved system.

## ABI29 interface agreed with source author

Retain ABI28 exported numerical arrays, with geometry-specific lengths and ABI29:

| Export | Words per PE | Meaning |
|---|---:|---|
| pilot_input_bits |6 u32|Immutable chi[3], B[3] |
| pilot_status |24 u32|Method lifecycle and numerical counters |
| pilot_vectors |12 u32|Final q, fresh r, last p, projected gradient |
| pilot_snapshots |12 u32|First raw Hp, pre-P2 checkpoint q, raw last Hq, first p |
| pilot_scalars |12 u32|Retained denominator, sums and checkpoint scalars |
| pilot_time |6 u16|Root post-setup method bracket |
| q_column_bits |21 u32|SDK column-vector observations |

The full dynamic/static export contract remains pending the source author's final
manifest. Do not apply the ABI27 dense status40 schema to SDK bridge status24.
Do not keep old 1000-PE constants, root(39,24), 3000 denominators, or 75-word column
vectors. Root is now (4,6), PE census35, row count105, column length21.

## Required gates before and after execution

1. Freeze source, geometry, matrix, chi/B and compile command. Independently decode
   every source initializer into the exact H32 operator and check static padding.
   A compile manifest is not evidence of actual initialized ELF contents.
2. Require successful fresh compilation, all35 expected initialized PE images,
   actual image hashes and memory bounds, actual entry/import/export addresses,
   and exact initialized coefficient/index bytes. Reject partial/missing images.
3. Root checks pinned host/boot/process identities and absence of conflicting
   launches. Runtime admission binds the actual compile receipt and immutable
   payload. Use one bounded launch and preserve failures; uncertain launches are
   observed, never blindly retried.
4. Capture initial zero lifecycle/method status, all cold input words before and
   after execution, declared static readbacks, one start, every dynamic terminal
   word, raw widened memcpy wires, host operation census and timestamps. As this
   fixture is small, full static matrix readback is preferable; if only prefixes
   are collected, do not claim full runtime matrix persistence.
5. Audit every-owner reason/counter consensus, ABI29, no numerical/protocol errors,
   one terminal callback, completed=launched H/SUM counts, final logical Hq mode
   and physical compensated mode0, true-check/restart counts, and all transposition
   and SDK protocol fields against the new source. End-to-end root clock includes
   cold setup and all H/conversions. Setup/last-H clocks are not a full breakdown.
6. Replay P2/checkpoint scalar arithmetic with the authenticated collective order
   and new35-PE shape. Existing ABI27 math is a method reference; old protocol,
   ownership, reduction tree and arithmetic qualifications do not transfer.
7. Audit the first raw Hp against the saved actual first p, and the final raw Hq
   against the saved **pre-P2 checkpoint q**, not the post-projection terminal q.
   Existing SDK acceptance uses an exact gamma117 dot-error check and explicitly
   does not assert bitwise serial-Neumaier equivalence. A fresh105-row bound and
   input/output mapping must be reviewed; no fabricated intermediate-H replay.
8. Independently accept the terminal q as specified above, then join raw evidence,
   complete host session, simulator exit/fatal/process outcome, source/ELF receipt,
   retrieval and final custody ACK. Readback success alone is not native acceptance.

## Allowed conclusion

If all gates pass, this demonstrates one independently accepted complete cold
CHO105 QEq solve using the SDK-derived resident controller on the simulator. It
does not establish 3000-atom feasibility, a faster solver, generality, physical
hardware behavior, or novelty. If arithmetic replay cannot be qualified, report
an independently accepted endpoint with the unresolved qualification explicitly;
do not silently grant the stronger strict-arithmetic result.
