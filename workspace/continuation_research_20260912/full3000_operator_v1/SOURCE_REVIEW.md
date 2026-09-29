# Shared operator source review

Scope: source-v1, prior to numerical execution. Ten local source regressions
pass. These check source properties, not CSL semantics or fabric liveness.

## Preserved arithmetic and storage

The ordinary north/south calculation bodies, local calculation, directional
merge, owner accumulation, initialization, and spmv entry body are preserved
from the full-water SDK derivative. Its north bounds correction is retained.
The only ordinary payload change is the previously reviewed offset-zero row
scratch send, with separate east and west scratch buffers. It does not change
the scalar accumulation order. It also does not establish host-CSR bit identity.

The Kahan implementation uses separate multiply and add instructions with the
same explicit DSR helpers as native_kahan_hq_v2. It retains sum and correction
across all 40 column blocks, and returns the final sum. Per-block prefix and
packet histories, Neumaier correction buffers, and owner-arrival histories are
absent. The compiler must determine the actual static image footprint.

The operator harness retains one gathered 75-word column, one 241-word packet,
three output observation words and 24 native status words per PE. It does not
allocate the planned full-solver checkpoint histories or implement PCG. Its
compiled footprint cannot be described as full-solver fit.

## Resource and lifetime boundaries

There is one imported SpMV module and one binding of each inherited local task.
Nine functions/tasks dispatch on one mode fixed for the full H call. Kahan
gathers during the vertical stage; ordinary mode computes directional partials.
Both paths require the physical north and south reset completions before
horizontal work. The ordinary callback checks both RX/TX directions drained;
the Kahan callback follows physical west TX completion.

The Kahan east-send completion clears its armed state before arming the west
receive into the shared packet. The two row-TX scratch arrays are ordinary-only
and are reused after that direction's previous value-send callback. The explicit
scalar DSR helpers run only in the Kahan local compute stage after Q_READY.
Task/queue declarations are inherited, but actual compiler register allocation,
stack/spills and mixed-mode runtime liveness still require qualification.

## Rectangular ownership and common decisions

The previously generated 1000-owner schedule is imported only by layout. A
small per-PE compile-time struct is passed into the kernel. Row-owned source
words are never modified by the permutation. The separate received packet
updates the native input only after source/epoch validation.

Each of three phases has idle/send/receive roles. Idle PEs still enter its common
barrier. Callback counts use the actual non-idle prefix of each PE's schedule,
not the phase ordinal. Expected global send/receive counts are 496, 496 and 4.
Final local checks require exactly one send and one receive for a nonfixed owner,
or one local copy for a fixed owner, and exactly three committed values.

Every call must use the next consecutive epoch (1..4), with fixed mode sequence
ORDINARY, KAHAN, KAHAN, ORDINARY. A local epoch or mode disagreement sets an error
before the common PRECHECK/READY decision. Protocol SUM contributions use a
boolean error flag; local error counters remain latched. Errors during the
permutation do not suppress later scheduled phases. The final common error
decision stops before native entry. Bad Kahan packets drain fixed traffic and
reach the common completion; invalid internal callback state may instead reach
the bounded watchdog and is not a successful completion.

## Remaining numerical gate

Use the exact frame997 matrix, with authenticated native packing and no reference
outputs in the VM package. Exercise both mode transitions and consecutive Kahan
calls with distinct row-owned inputs. Read all 1000 PE statuses, native inputs,
gathered columns where applicable, and outputs; verify exact matrix persistence.
Audit Kahan outputs against an independent ascending-column FP32 implementation.
Audit ordinary outputs against the represented matrix with a prospectively
specified forward-error bound. Freeze this numerical gate before launching it.
No correctness, speedup, or accepted QEq endpoint follows from source tests alone.
