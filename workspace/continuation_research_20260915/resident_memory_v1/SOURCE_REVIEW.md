# Source review: outlining checked scalar arithmetic

## Decision and review scope

The next bounded candidate should insert `noinline ` before exactly
`pilot_inspect`, `pilot_add`, and `pilot_mul` in the original paired pilot.
Compared with the measured inspect-only candidate, this adds only the add and
multiply function boundaries. No other annotation, arithmetic expression,
validation check, buffer, callback, collective, or source file should change.

This review supports a compile-only investigation. It does not establish
compiled calling-convention correctness, stack safety, fit, execution, or a
performance benefit. At the time of this review the new generated candidate
was not present; its exact inventory, hashes, and source reversal must be
verified separately before launch. The analysis below concerns the exact
three-prefix transformation of the reviewed parent bodies.

The original kernel hash was independently read as
`dcdb969c41d1a81ca30e58a798399feede682db2f41b35f3f9df9ca2d876b278`;
the original math fragment hash was
`9c9730ae64f6921f2135f24d664327bf3d0d5ca661e5eb7537c6659382ed508c`.
Removing the three prefixes must restore these bytes. The measured inspect-only
kernel has SHA-256
`b15469775a2416d2b61ebaaf1c26607dd7d8cfd2af7556e4c218981a968d62fa`.
The unsuccessful reduce annotation is excluded.

## Why these boundaries are worth testing

The inspect-only objects emit `pilot_inspect`, `pilot_sub`, `pilot_project`,
`pilot_reduce`, and `pilot_sqrt` separately; add and multiply have no separate
function symbol. The remaining `barrier_done` bodies occupy
14,560 / 14,596 / 14,644 / 15,404 bytes on owners 0 / 41 / 519 / 999.
The fragment contains seven explicit add call sites and eight multiply sites,
including calls inside dot products, sums, and short vector loops. These are
source call-site counts, not dynamic counts or proof of emitted duplication.

Each arithmetic leaf repeats scratch setup and explicit DSR operations.
Outlining them is a concrete hypothesis for sharing that code while retaining
the existing checked arithmetic. No byte saving is predicted. The preceding
inspect annotation changed other compiler inlining decisions, so local symbol
shrinkage alone cannot establish a net improvement.

## Arithmetic and nested arguments

`pilot_add` stores its two scalar parameter values in `pilot_aa` and `pilot_ab`, reloads
the destination and both source DSRs, executes one `@fadds`, and passes the
scratch result through `pilot_inspect` before returning an f32 result.
`pilot_mul` copies its first input into local scalar `aa`, stores the second in
`pilot_ab`, reloads the destination and source-1 DSRs, executes one `@fmuls`
with scalar `aa`, and inspects the scratch result before returning.

This describes the source expressions, not a physical pass-by-value ABI.
The official CSL documentation specifies immutable parameters but leaves
value-versus-reference parameter passing unspecified. Compiled argument
preservation therefore needs qualification rather than an assumed calling
convention. [CSL syntax: functions](https://sdk.cerebras.ai/csl/language/syntax#functions)

Preserve these bodies exactly. Do not replace them with native scalar
expressions, a fused multiply-add, vector arithmetic, a combined unchecked
operation, pointer-returning scratch, or checks deferred to a later stage.
Those changes would need a different numerical argument.

The source contains nested uses such as
`pilot_add(pilot_add(a[0], a[1]), a[2])` and
`pilot_add(pilot_z[j], pilot_mul(beta, pilot_p[j]))`.
The inner expression produces an f32 result before the outer arithmetic uses
that result and overwrites common scratch. None of the outer input arrays aliases
`pilot_aa`, `pilot_ab`, or `pilot_ac`. In a dot product the successive products
are assigned to scalar values `x`, `y`, and `z`; they must survive later scratch
writes as ordinary values, not aliases of `pilot_ac`.

The new compiled ABI must preserve this behavior. In particular, a live first
argument or earlier product may need a register or spill while another call
executes. Source identity does not prove the compiler's preservation of those
values. Keep the association and separate rounding boundaries unchanged, and
retain tests that exercise nested sums, dot products, multiply-then-add, signed
zero, invalid results, and the diagnostic counter.

## DSR and protocol safety at source level

The add and multiply leaves contain no `.async` option, fabric send/receive,
task activation, callback launch, allreduce, or escaping pointer. Each leaf
loads every DSR it actually consumes before the arithmetic operation. Multiply
uses its local scalar for source 0; it does not consume an old source-0 DSR
left behind by add. The inspect/regular/error chain uses no DSR or arithmetic
scratch. Thus there is no source-level asynchronous operation extending from
an inner arithmetic leaf into an outer one.

The existing wrapper invokes pilot math after a completed reduction callback
or the completed H wrapper. In the H DONE path it sets `active = false` before
calling `pilot_h_done`. Pilot reduction completion clears `pilot_armed` before
using arithmetic. `pilot_reduce` still inspects its value before constructing
the common error lane and launching the next collective. The proposed change
must leave these callback boundaries, phase transitions, three collective
lanes, and error propagation byte-identical.

This is a source-level lifetime argument, not a new proof of all native SDK
resource behavior. The native reduction shares source-0 DSR 1 with pilot add;
the existing completed-callback assumption remains essential. Do not move
arithmetic earlier, run it during an active operator, or introduce overlap.

## Stack, register, and measurement risks

An outlined add or multiply can call the separately outlined inspect helper,
introducing another actual call frame and additional live argument state.
This can change register pressure, spills, dynamic stack demand, instruction
placement, and cycles. A retained 128-byte static stack buffer is not proof
that the new maximum call depth fits. Emitted stack usage or a conservative
call-chain bound must be checked before runtime qualification.

Measure total allocated object storage, including all new helper bodies and
any changed initialized data, BSS, or scratch. Compare against both the original
paired pilot and inspect-only result. Confirm exact raw coefficient payloads
and static diagnostic arrays. A raw ET_REL total is not a linked endpoint or
an exact overflow value. Four selected owners cannot establish full-grid fit.
The selected layout contains 996 stubs and must never execute.

If selected full-kernel images link, use the unchanged linked static gate and
then a separately scoped full-grid qualification. Runtime correctness and
performance remain unproven until that full-grid candidate passes the existing
numerical, protocol, and resource audits. Do not add further flags without
reviewing the evidence from this candidate first.

Local source and preserved object results were inspected. The official CSL
syntax documentation was subsequently read to qualify the parameter-passing
wording above. No VM connection, compiler, simulator, or scientific computation
was invoked.

## Addendum: generated candidate independently checked

After the preceding design review, `candidate-v1` became available. A separate
read-only PowerShell check, without importing or executing the generator or
rerunning its tests, independently established:

- The candidate source directory has exactly 1,010 regular files and no
  reparse points. Every size and SHA-256 matches the outer manifest.
- All 1,010 preserved parent files match their entries in the independently
  hash-pinned paired retrieval receipt. Exactly `kernel.csl` differs between
  the candidate and those parent files. All 1,000 matrix modules are unchanged.
- The kernel has exactly the three prescribed noinline prefixes and 27 added
  bytes. Removing those prefixes restores the original kernel hash above.
- The fragment has the same three prefixes; removing them restores the
  original math-fragment hash above.

The checked kernel is 43,579 bytes, SHA-256
`e59a57c3bfdf6845d9fd48390921d8b6f571226d8151c1c63fe2d53c3d8bf6bc`.
The checked fragment is 16,390 bytes. This closes the generated-source identity
gap recorded earlier without changing the compile-only verdict or remaining
ABI, stack, linked-fit, full-grid, and runtime qualifications.
