# Ordered native Hq qualification

11 September 2026. Continue the user's simulator research in a fresh namespace.
Preserve all existing source, evidence, reports and presentation versions.

## Question and bounded test

Can the existing 8-by-8 stationary compressed-column mapping implement canonical
complete-row FP32 Kahan Hq, including row-to-native input conversion and return to
row ownership, with correct asynchronous lifetimes? What is the complete
instrumented interval for this operator on the frozen 192-row arithmetic slice?

Implement the design in ../native_checkpoint_v1/NATIVE_DESIGN.md. Use only the
original native192 fixture with arrays SHA-256
9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18.
Build a separately hashed input-only archive from its exact matrix/vector bits;
bind the original source identity and verify the extraction without H products.
Do not package unused reference or expected-output arrays.
Six fixed calls in one binary/session: s, t, q, s, t, q. Each call includes the
transpose, vertical column-vector distribution, physical-reset-safe Q_READY
boundary, eastward Kahan state carry, westward output return and completion.
Repetition tests reset/poison behavior; it is not six independent experiments.

Preserve every PE's column input, post-block sum/correction states, owned outputs,
transport counters/tags/errors and root-clock timestamps. Independent local saved
audit must compare all 18,432 prefix words and 1,152 output words to the qualified
host evidence and check the input, transfer, completion and clock contracts.
Do not send the new host oracle outputs to the device package for substitution.

## Arithmetic and protocol boundaries

Keep each row's represented coefficients in ascending global column order.
Use separately rounded multiply/subtract/add/subtract/subtract operations, sum
and correction initialized to positive zero, and final sum only. Empty blocks
preserve incoming bits. No fused multiply-add, block-summary substitution or
silent switch to directional Neumaier is allowed in this comparison.

Input transpose, vertical reset completion and Q_READY must finish before the
horizontal resources are reused. One packet buffer must remain immutable through
east-send completion before arming the west receive into it. Error paths must
drain predetermined traffic or stop uniformly before traffic begins. Synthetic
protocol modeling is supplemental evidence, not native fabric qualification.
An internal phase/buffer-lease violation must return without writing live storage;
if this stalls expected traffic, the bounded watchdog closes the failed attempt.
This fail-closed path differs from a data/tag error that can drain safely.

## Launch gate

Root reviews the source, host driver, independent saved audit and transport after
local synthetic tests. No agent other than root initiates network or SDK work.
After that review, freeze a fresh package and current UTC deadline. At most one
execution SSH connection to ubuntu@13.48.56.68 using crbrs.pem, strict known-host
checking and ConnectionAttempts=1; no retry. Fresh remote namespace:
/home/ubuntu/qeq-kahan-hq-20260911-v1.

The authenticated operation checks VM identity, exact SDK image/helper, source
bytes, at least 2 GiB available RAM and at least 1 GiB free disk. One compile is
bounded to 180 seconds, one conditional trace-suppressed simulator session to
240 seconds, runner to 540 seconds and local transport to 720 seconds. Preserve
failure evidence and bounded termination status. No cleanup, installation,
resizing, physical execution or revival of old sealed Run003 workflows.

Before runtime, inspect emitted ELF resource/memory evidence. After runtime,
recheck the images and separately inventory any generated auxiliary images.
Do not equate named payload storage with total SRAM/stack fit. A compilation or
protocol failure closes this attempt; diagnosis precedes any new proposal.

## Interpretation

The 192-row fixture is an arithmetic principal slice, not a standalone chemical
system. This is one H operator, not the full accurate checkpoint or QEq solve.
The root READY-release to DONE-gather interval includes wrapper/protocol and
observations; do not subtract earlier wrapper measurements. Previous ordinary
or Neumaier operator measurements use a different arithmetic contract and are
context only, not an accuracy-matched speedup denominator.

Stop on unsupported resource ownership, unsafe buffer lifetime, failed memory
gate, native mismatch, missing reset/packet or timeout. Report feasibility and
cost honestly. Eight serial column stages may make this exact-order path costly.
Full projections/statistics/division/sqrt/decision integration, reliable pure
auxiliary baseline, held-out workloads and accepted-solve timing remain open.
