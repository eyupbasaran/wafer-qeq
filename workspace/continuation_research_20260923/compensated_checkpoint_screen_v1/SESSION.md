# Full-size compensated checkpoint screen

## Live operation, 23 September 2026

The full compensated operator compiled successfully. Its receipt is
`3f20bb82e02437a1fb3256cd5c3c1fa2ab8c325357431aecef40a47d4f00e652`.
All 1,000 compute images and all matrix initializers passed their checks.
Maximum allocated static end is 39,424 bytes; the admission limit remains
48,128 bytes including the required 1,024-byte reserve below 48 KiB.
This is operator-only fit, not full-solver fit. Specializing the old multi-mode
source removes reachable code; its smaller image is not evidence that adding
compensation reduces memory in a matched comparison.

Compilation took 698.28 host seconds. The 2,045-file evidence retrieval and
exact acknowledgement completed. The acknowledgement cancelled the shutdown
countdown; the VM remains on as requested.

Driver derivation, 31 inherited driver/custody tests, package preparation and
local launch review passed. The package contains 1,037 files and 119,643,603
unpacked bytes. Numerical functions and thresholds remain unchanged.

The sole active simulator transport is local exec session **73226**:

- Job: `qeq-compensated-checkpoint55-runtime-v1-20260923`
- Remote: `/home/ubuntu/qeq-compensated-checkpoint55-20260923-runtime-v1`
- Launcher: `runtime_control_v1/launch_once.py --launch-approved`
- REGISTERED was observed in the existing capture.
- Exactly one saved-q55 call in one fresh SDK session, no matrix H2D or compile.
- Runtime cap 5,400 seconds; do not extend or duplicate this live operation.

No native numerical outcome exists at this writing. Poll the same session;
do not open another SSH merely to observe it. When retrieval completes, inspect
the small result and operation files, acknowledge the exact receipt with the
prepared acknowledgement helper, and run `finalize.py` only after successful
readback and acknowledgement. A failed operation still needs preservation and
acknowledgement, but it cannot be labelled a numerical failure without output.

## Turnaround observations from the preserved ordinary run

The old native ordinary q55 result recorded 249,380 instrumented device cycles
and 1,319.09 host seconds. Existing host-stage logs attribute 1,316.32 seconds
to 41 blocking D2H spans. This does **not** mean those seconds are pure transfer
overhead: the first post-launch D2H (`run_config`, 630.95 seconds) can also wait
for outstanding scientific execution. The launch call itself returned quickly.
The other large spans include `q_column_bits` readback and initial/final matrix
prefix reads. Do not subtract these times to invent a device arithmetic metric.
Use common device timestamp boundaries for any matched native comparison.

Repeated calls can amortize initial/final prefix reads, but a three-call protocol
still requires actual reset and cumulative-counter qualification. The current
single-call binary rejects epoch 2; it cannot provide that proof by reuse.

## Follow-up implementation work

The additive `../compensated_repeat_v1` work prepares three sequential mode-0
calls on q55, q48, q55, with separate per-epoch accuracy audits. The source
derivative changes only guards/comments; native reset behavior is still unproven.
A matched ordinary baseline is also being prepared with the same single-mode
guards, instrumentation and explicit FP32 product expression. No second native
operation is launched while this simulator is active.

The directional local-Kahan/owner-Neumaier model passed its 12 fixed cases,
but its worst q55 residual proxy (4.6858e-7) has less margin than the current
directional Neumaier/Neumaier model (4.1074e-7), against the same 5e-7 gate.
These local models are tuning evidence, not distributed measurements.

The publication goal remains unachieved. A passing saved-q product would be
useful numerical scaling evidence, not a new device-computed solution, a full
solver speedup, or a novel compensation algorithm.
