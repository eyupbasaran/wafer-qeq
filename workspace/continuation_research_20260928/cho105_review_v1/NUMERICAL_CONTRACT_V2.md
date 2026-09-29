# Prospective ABI29 numerical acceptance and operand correction

28 September 2026. This supersedes the raw-last-Hq operand sentence in
ADMISSION_PLAN.md; that earlier file is preserved unchanged.

`pilot_begin_checkpoint` saves q before two projection passes in
`pilot_snapshots[3:6]`. Phases20/21 then project the live q, and only afterward
`pilot_launch_h(1)` copies it to `row_input_bits`. Therefore the final raw Hq
operand is the final `row_input_bits`, which must equal the canonicalized bits
of terminal q. The pre-P2 snapshot is transition evidence, not that operand.
The first raw Hp operand remains saved actual first p in `pilot_snapshots[9:12]`.

The local auditor will enforce:

- Exact frozen operator/input/reference identities, closed portable raw-wire
  capture, full initial/final matrix persistence, one cold start, source-specific
  all35 terminal lifecycle/counter/transpose fields and ordered root clocks.
- For each of105 entries of first Hp and last Hq, exact rational error against
  the represented FP32 dot product at most `117/(2^24-117) * sum(abs(Hij*xj))`.
  This is a fixed empirical acceptance inequality. It is not a universal error
  theorem for parallel Neumaier and does not certify all intermediate H calls.
- True original-operator endpoint relative projected residual <=1e-6, maximum
  charge error <=1e-6, and scaled neutrality <=2^-24. Native reason1 and unchanged
  online residual <=5e-7 are also required. Cap/error is preserved as nonacceptance.
- Conditional replay of the final gradient using actual raw Hq and captured
  projection mean words, and the exact source-level35-PE collective association
  for reported charge sum/L1 and Jacobi denominator. This does not grant a new
  compiler division/sqrt/reassociation certificate or a whole-recurrence replay.

All reference and numerical-auditor files stay local. Final native acceptance
also requires root's source/ELF/host-session/receipt/ACK/fatal-process custody join.
No performance, generality, publication or physical-device claim follows from
this one small-system regression.
