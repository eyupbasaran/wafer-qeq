# Exact source association and assurance boundary

The inspected copied common-allreduce PE has SHA-256
`9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3`;
its layout has SHA-256
`c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3`.
These are the preserved native192 compensated sources, not a new device build.

For one input lane a[y,x], each eastern PE keeps its own input as accumulator:

`R[y] = RN32(...RN32(RN32(a[y,7] + a[y,0]) + a[y,1])...+a[y,6])`.

The final root similarly keeps its own row result:

`S = RN32(...RN32(RN32(R[7] + R[0]) + R[1])...+R[6])`.

There is no initial positive-zero addition. `reduce()` changes the memory and
fabric DSD lengths to n. At the destination, each callback schedules one complete
elementwise `@fadds` of that length, with in-place source0/destination and fabric
source1. Same-color routing and switch-advance data/control ordering serialize
sources west-to-east and north-to-south. The root broadcasts by `@mov32`; it adds
nothing during broadcast. The length3 operation has no cross-lane reduction.

Consequently n1 calls on separate saved lanes and one n3 call prescribe identical
per-lane operations and operands, provided source values are identical, callbacks
are sequential, and the actual compiler/fabric obey the reviewed SDK contracts.
This is a source-level equivalence argument, not a universal floating-point
allreduce guarantee. The fixed device gate still must establish all64 outputs,
poison/reset behavior, repeats, resource allocation and clock observations.

The library performs the column phase at every x, not only x7. It therefore
executes112 adds per lane across the grid (56 row and56 column),336 for3 lanes.
Only63 adds per lane are in the final root result dependency graph; the other
column results are overwritten by broadcast. Maximum input-to-root depth is14.
These logical arithmetic counts are not latency or byte traffic.

The independent helper uses integer dyadics and binary32 round-to-nearest,
ties-to-even. All-negative-zero inputs yield negative zero; mixed zero signs or
exact nonzero cancellation yield positive zero. Every bit is compared. NaN,
infinity, overflow, subnormal operands and exact subnormal add results are
rejected prospectively rather than assuming the device's FTZ behavior. These
domain restrictions apply to the fixed accepted fixture, not all possible SUMs.

The generated adversarial tests distinguish east/south-first seeding from
ascending-index folds, exercise even/odd halfway rounding and sign bits, and
mutate each observed field. They are not scientific input runs. The new wrapper
was read completely and its author confirmed every expected status field.
Nine synthetic groups passed once under the preserved local watchdog60:
`tests-v1/result.json` records0.3967131 whole wall seconds and0.34375 child CPU
seconds, return0 and known termination. No actual fixture, device capture,
compiler, network operation or scientific input was evaluated.

## Frozen saved-output audit

`audit_saved.py` independently reconstructs all three fixed per-PE fixtures from
the authenticated earlier192-charge input; it performs no matrix product. Local
residual-square contributions use their exact dyadic literals, and charge/absolute
charge contributions use the separately specified positive-zero-seeded local
three-value folds. The global SUM oracle never trusts the producer's expected
arrays. Source charge/provenance, all8 NPZ arrays and their metadata are checked.

The complete success capture has20 before/after records,161,920 staging words,
230 operation receipts,1,536 numerical output words and384 wrapper poison output
words. Checks include all64PE outputs and echoes, fresh host A5 poison, device
DEAD poison, signed bits, lane/body/wrapper counters, all four reset native
diagnostic fields, repeated-mode equality and causal root-only48-bit timestamps.
The parser rejects partial records, unknown runtime-output files, changed hashes
and non-completed operation receipts.

The parent caught a prospective receipt-order mismatch in the draft: frozen
driver order places the three FP32 protocol receipts before the four native
diagnostics. The draft's self-generated synthetic capture used its same wrong
order. Both audit and synthetic expected order were corrected before actual
saved-device audit; an additional integration test now executes the actual host
driver through its fake SDK and audits the resulting files. No device source,
package or actual experiment was changed. Earlier test receipts remain preserved.

Final `tests-v3` passes15 groups in one child:0.8070239 whole wall seconds and
0.75 CPU seconds. The three test invocations together used1.8943565 whole wall
seconds and1.71875 CPU seconds. All cases were synthetic, and no actual source
fixture or device output was read by this reviewer.

Frozen audit source hashes:

- `audit_saved.py`: `c42d97983265d04f714ff1a16c70a6ec2295dd033a1cb3a383c14d57e123dfea`
- `reduction_oracle.py`: `63046639881ae59e6a8c31728c8dff1d3805a59c3f5ef363f67173cc64ab1062`
- `binary32.py`: `6de0afc22a1ad70756cebb071ee4f577b09caf95e91362d77f37acfc9c7c7cec`

CLI: `audit_saved.py --evidence-root DEVICE_EVIDENCE --fixture-root FIXTURE_DIR
--fixture-sha256 PARENT_FROZEN_SHA --output NEW_REVIEW_OUTPUT`. The parent owns the
single bounded actual invocation and independently authenticates the package,
retrieval archive, operation/termination, trace suppression and ELF inventory.
Those infrastructure gates are explicitly outside this narrowly scoped parser;
it is not sufficient by itself to qualify an unauthenticated remote capture.
