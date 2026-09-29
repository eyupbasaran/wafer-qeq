# ABI30 selective-policy portable capture

This is a local, mechanically derived capture driver for the two separately
compiled CHO105 policies. It has performed no SDK, compiler, simulator or remote
execution. A real per-policy compile admission is still required from the root.

The driver requires `--arm sdk --accumulation-policy 0` or policy `1`. Policy is
bound to the admission, exact source manifest, compiler parameters and session;
it is never selected from returned numerical data. No new host control input is
uploaded. There is one cold start, one input upload and one native launch.

Each session captures all 42 exports initially and finally plus the prepared
input, totaling 85 D2H calls and 66,080 widened u32 words. Full static matrix
persistence and raw upper wire bits remain observable. `arith_status` is an
eight-u32 observation, not a driver-side numerical acceptance decision.

The successful status is `PASS_CHO105_SELECTIVE_READBACK_ABI30_ONLY`. It says
only that the closed capture lifecycle completed. An independent auditor must
check the represented operator, full solve, policy census and endpoint gates.
The final raw Hq operand is the final post-projection `row_input_bits`, which
must match terminal q; the pre-projection snapshot serves a different check.

Local testing completed: 27 fake-SDK/identity tests and three source-derivation
tests passed. The fake-SDK suite blocks network and process launches. Both
policies are exercised, including wrong-policy rejection, incomplete reads,
dirty initial state, changed static matrices, stop failures and unconverged
synthetic outputs. No synthetic PASS is an actual compile/runtime admission.

`FREEZE.json` was preserved as written before tests and therefore still states
`local_synthetic_tests_pending: true`. The later test receipt records completed
tests without replacing that earlier record. Driver and contract pins remain
unchanged after testing.
