# Three-H checkpoint/restart diagnostic

This is an isolated diagnostic derived from full solver V3. It is not a full solve,
a solver speed comparison, or a replacement for production evidence.

## Question

Does the native solver execute one cold update, a real rejected Kahan checkpoint,
and a restart followed by a correct ordinary Hp, on the existing 3000-row frame997?

The required path is H0 -> Hq -> H0, with one update, one checkpoint, one restart,
three completed H calls, 30 completed SUM collectives, and one terminal consensus.
An accepted first checkpoint is `not exercised`, not a diagnostic success.

## Preserved behavior

Matrix, permutation, chi/B, native H0/H1, routing, collectives, arithmetic order,
online tolerances, poison checks, and production source files remain unchanged.
The separate candidate forces its first checkpoint after update 1 and returns
reason 5 after epoch 3, before a second charge update. Its ABI version is 2.

The vector export grows from four to eight words per owner: q, fresh r, restarted
p, and Hp. Five no-longer-needed scalar slots hold the actual native quotients
used for residual projections, constrained Jacobi, and p projections. They reuse
existing storage. The declared storage increase is 16 bytes per owner. Compiled
code size, alignment and stack must still be checked; declaration size is not fit.

## Independent checks and limits

The local checker reconstructs canonical row-order Kahan Hq, uses the authenticated
SDK reduction association, and checks residual/restart vector bits. It replays
captured division results and reports their equation errors; this does not certify
native division/square-root accuracy. Initial update arithmetic is not independently
replayed by this compact checker. Its q remains the checkpoint q by the authenticated
control path, which makes no subsequent q write before return.

The third Hp uses the existing exact gamma112 bound and normal/zero/overflow/order
assumptions. Unsupported assumptions are failures of qualification, never passes.
Source identity, actual compile receipt, runtime custody and native execution are
separate required checks. Synthetic test fixtures are never native evidence.

## Execution stages

1. Local source relation and adversarial tests, before compiler work.
2. One selected eight-owner compile, 240-second compiler cap, no simulator.
3. Inspect all selected images against the unchanged 48128-byte static ceiling.
   Failure stops progression to a full build. The 1492-stub image can never run.
4. Only after selected fit: all-real compile, all-owner static audit, then a
   separately prepared one-session runtime with a finite reviewed budget.

The current VM is the existing EC2 instance i-05427334d0e0bf830. The fresh namespace
for stage 2 is /home/ubuntu/qeq-checkpoint-probe-selected-20260922-compile-v1.
No existing experiment is overwritten, retried, deleted, or cleaned up. Compiled
outputs must be retrieved and their process termination verified before guard
acknowledgement. No physical Cerebras hardware is used.

## Research interpretation

A pass establishes checkpoint/restart path feasibility only. A converged native
solve with independent charge/residual/neutrality checks is still needed before a
matched-workload performance comparison. The previous 35% improvement concerns
simulator experiment turnaround, not the solver's instrumented compute cycles.
