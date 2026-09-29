# Full3000 runtime continuation: bulk qualification incomplete, small I/O passes

12 September 2026. The existing operator was exercised in the SDK simulator.
The full numerical operation reached its time bound before its first scientific
entrypoint. A separate small-transfer diagnostic passed on the same compiled
images and all 1,000 compute PEs. No H output, QEq endpoint or speedup was obtained.

## Completed numerical-reference preparation

The fixed frame997 input and both test vectors now have an independently reviewed
host oracle. Eleven numerical tests pass. All 1,259,670 packed coefficients were
decoded and compared with the exact frozen CSR; a separate integer accumulator
checked 6,000 exact dot-product/absolute-sum pairs. Canonical Kahan references
and the existing gamma117 rule are unchanged. References remain off the VM.
See `numerical-oracle-v1/manifest.json` and `RUNTIME_PLAN.md`.

## Full-dump runtime-v1: incomplete

One launcher SSH and one simulator session reused exact compile-v3 images. The
driver returned from nine H2D API calls, then waited at its first full
`mat_vals_buf` D2H. Immediate H2D returns do not establish PE-side completion:
the first read may wait for queued uploads too. No `start` call was reached.

The 1,200-second watchdog sent TERM, then KILL after the grace period. The process
group was confirmed terminated; its status reports return code -9 and total
orchestration duration 1,210.14 seconds. There was no trace-size or sim.log-size
limit failure. The simulator logged termination at 1,838,441 simulated cycles;
these are setup/transfer simulation cycles, not an H-operation measurement.
There is no returned driver output/capture or native H output.

All 1,044 returned files, including the manifest, were retrieved and authenticated.
Receipt: `3bdf2a6aba918c139c242bd8a0bcffd671185eea9e8f912d7e3ba43d3a96abf0`.
The separate local numerical audit correctly remains failed/incomplete. It does
not convert successful retrieval into scientific success. Two separately
recorded read-only progress/resource SSH observations launched no computation
and made no remote writes. All old files remain intact.

The duration plan was too optimistic. Earlier local records already showed high
full-frame transfer cost, and the older full-water SDK baseline had never been
launched. Its synthetic captures were not a successful runtime precedent. This
warning should have been incorporated before choosing the whole-session bound.
Busy CPU use and the elapsed limit do not distinguish slow progress from a
size-dependent communication problem; no deadlock conclusion is justified.

## Exact-build small I/O diagnostic: pass

A separately recorded fresh namespace reused the same 1,018 build files. It
performed no compiler invocation, chemical matrix upload or scientific entrypoint.
The prospective 180-second diagnostic contained exactly these roundtrips:

| Payload | Scope | Checked words | Blocking read interval, host seconds |
|---|---|---:|---:|
| Two control words | One PE | 2 | 2.47 |
| Two coordinate-coded control words | All 1,000 PEs | 2,000 | 6.52 |
| Sixteen exact FP32 integer values at matrix-array prefix | All 1,000 PEs | 16,000 | 34.18 |

All 18,002 words matched. The single runtime process completed cleanly in 45.41
host seconds. Its return and independent local replay pass. The local audit
reconstructed the payloads independently, checked the exact six-transfer
sequence, original images, generated auxiliary inventory and clean termination.
These host intervals can include queued uploads and simulator work; they are
not device bandwidth or scientific performance results. They do not justify
linear extrapolation to a complete matrix upload.

Receipt: `665ce7b6b476c96533a2d615b77587412746ffbbe1cdbd73f3947b574b449bb7`.
Evidence: `io-diagnostic-v1/retrieved/`, `io-audit-v1/result.json` and
`io-audit-launch-v1/result.json`. Nine diagnostic tests and 12 transport tests
passed in their separately preserved local capture directories.

This demonstrates small control/matrix-prefix I/O on the exact 40x25 geometry.
It narrows the immediate investigation; it does not prove that bulk transfers
complete, rule out a size-dependent defect, or qualify SpMV arithmetic.

## Revised next step

Do not repeat the same full-dump experiment with an arbitrary new timeout.
`KNOWN_ANSWER_GATE_V2.md` describes a prospectively separate test that retains
all output, ownership, control and numerical checks while replacing full matrix
dumps with fixed small prefix echoes. It would qualify outputs on the two fixed
vectors, without asserting complete device-matrix persistence.

Full matrix upload still requires 4,678,000 logical elements. The tiny diagnostic
does not establish its completion time. Before another full-size scientific run,
qualify a bounded upload-volume progression or investigate supported static
matrix initialization that avoids fabric upload during simulator setup. Any
initialization change needs a separate compiled/input identity and matched
measurement scope; no unsupported direct-memory injection or silent gate change.
Choose the next whole-session bound from that evidence, not the earlier1200s
assumption. The lower-transfer scientific driver has not been implemented or run.

The previously measured 832-byte static headroom remains unchanged.
`MEMORY_REDESIGN.md` specifies a 960-byte raw-storage overlay candidate; it has
not been compiled and still would not resolve full-solver fit by itself.

## VM state

The user explicitly observed AWS shutdown behavior **Stop**. That attestation
is recorded. The user also asked to keep the VM running, so no shutdown was
requested. The guard timer is enabled but no countdown is armed.

Runtime-v1's receipt was acknowledged only after a new durable diagnostic job
was registered. The new active job prevented any countdown during that handoff.
The diagnostic is now finished; its evidence is retrieved and locally audited,
but its guard receipt is deliberately unacknowledged (`awaiting_results`). This
keeps shutdown disarmed while preserving a durable no-shutdown blocker. No
experimental process from this unit remains active. A later job should use the
same durable handoff before acknowledging this diagnostic, or an explicitly
approved shutdown workflow should acknowledge it and arm the timer.

No remote cleanup, user-document modification or physical WSE execution occurred.
