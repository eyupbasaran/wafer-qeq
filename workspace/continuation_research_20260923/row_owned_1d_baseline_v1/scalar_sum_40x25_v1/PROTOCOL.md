# Resident scalar SUM calibration, 40 by 25

This fixed microbenchmark fills an unmeasured cost in comparing solver
formulations. It is a standard collective benchmark, not a solver or novelty
claim. The collective implementation, color7, tasks8/9/22/23, queue3/6 and
DSR1 are byte-identical to the frozen strict full solver. The compiler can
produce a different instruction footprint in this small standalone context.

One cold start performs widths1,2,3 in that order. Each width has one warmup
and three timed repeats. All12 bodies and their output are retained. Each body
is enclosed by the same READY/DONE collectives; one common PRECHECK gives37
total collective calls. Inputs are fixed normal/zero FP32 words on every PE,
including cancellation/absorption in lane3. The host verifies all outputs on
all1000 PEs against the pinned exact-binary32 source-order reduction oracle.
Widths use prefixes of the same three input lanes. Every body reloads its
local contributions; inactive result lanes stay poisoned.

Two clocks are reported separately for every case. The body clock starts at
the root just before the allreduce invocation and ends at the first callback
timestamp, before validating outputs or invoking DONE. It includes timestamp
copy/dispatch and callback-entry overhead. This is the root's local completion
callback, not a barrier proving that every other PE has entered its callback.
The wrapper clock starts before the
READY broadcast and ends before the DONE broadcast, matching the boundary
convention of the old8x8 test. No wrapper subtraction is performed. These
instrumented costs are a calibration, not exact in-solver latency. Three
repeats do not establish statistical uncertainty, bandwidth or scaling.

The pinned library establishes each rightmost row accumulator from its own
word and adds x=0..38 through sequential fabric receives. The bottom-right
column accumulator starts from its own row sum and adds y=0..23. Other columns
also reduce, but the final broadcast originates from the bottom-right result.
The same lane-wise @fadds applies to all requested widths; there is no lane
cross-reduction. The unchanged pinned oracle reproduces this exact binary32
association and signed-zero rule. Library pe.csl lines265-282,454-490,631-651
and the routing configuration are the source evidence; actual output checks
remain mandatory rather than assuming compiler behavior from this reading.

The first input/status reads require cold zeros, one input-only H2D is echoed,
and one launch chains every body. Thirteen D2H calls save all raw wire words;
root-only timestamps reduce readback volume. One SDKsession is stopped once,
with no compiler or retry in the driver. Actual compile receipt,1000-ELF
static-memory reserve and closed build identities are required at runtime;
external custody and ACK are additional gates, not supplied by array checking.

Prospective bounds are chosen by the parent before execution. There is no
automatic extension or new runtime authorization in this source preparation.
The strict full-solver progress experiment remains first in the VM queue.
The expected return is a credible Csum(1/2/3) range that can falsify cost-model
claims about auxiliary versus projected solves; it cannot predict a native
accepted solve or convert logical sums into a QEq speedup.
