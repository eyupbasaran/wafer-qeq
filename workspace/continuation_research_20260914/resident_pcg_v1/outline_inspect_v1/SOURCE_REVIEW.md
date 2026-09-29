# Independent source review: isolated pilot_inspect outlining

## Verdict and scope

The generated candidate passes this source-only review. Its complete source
tree differs from the authenticated original selected pilot only by inserting
the nine bytes `noinline ` before the `pilot_inspect` definition. No source
discrepancy or changed mathematical policy was found. This verdict does not
establish compiler calling-convention behavior, memory savings, linking,
runtime liveness, numerical correctness, or permission to launch.

The review read existing files and ran read-only host checks. It performed no
network connection, compiler invocation, simulator run, or scientific
computation. This document is the only new file created by the reviewer.

## Independently checked identity

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Candidate kernel | 43,561 | b15469775a2416d2b61ebaaf1c26607dd7d8cfd2af7556e4c218981a968d62fa |
| Candidate math fragment | 16,372 | 8491c90caad0d19140d776a5c5f15979c8431d476b5f1c22c8de7fec67e677e6 |
| Candidate manifest | See file | 8c578ac956b6be72d1088f5026a3c5330d3b70495ecdd2ecbe234a8336203948 |
| Generator | 11,339 | 380c0a9830776566300cac9e854e7643cf26d7ae9ac89efedd4e7f0c19aa4170 |
| Candidate tests | 11,521 | c3278fde1fee352ec7927d9cf2c481c5d27f665d199ef4c23b615efe77b8a9ef |
| Existing 35-test record | 770 | 9cd1059f47d93fd8bc011ee826a60ca73dbad294c5de31eb439df529d8fec7ab |

Removing that single prefix restores original kernel SHA-256
`dcdb969c41d1a81ca30e58a798399feede682db2f41b35f3f9df9ca2d876b278`
and original fragment SHA-256
`9c9730ae64f6921f2135f24d664327bf3d0d5ca661e5eb7537c6659382ed508c`.
The unsuccessful `pilot_reduce` outlining change has not been accumulated.

All 1,010 source files were compared with the paired parent tree authenticated
by receipt SHA-256
`9ff9a02d7007c90b7c6e46eb6741e85f6fd480ee1e61461531f9a496a5f4d05c`
and selection SHA-256
`39f4a07293bdf2df0d5e0208a204ac09a27708eba751005e71de2c4d854d2bd6`.
Only `kernel.csl` differs. The 1,000 matrix modules, native communication
modules, layout, stubs, and original source manifest are byte-identical.
The unchanged inner source manifest is parent-lineage evidence; the new outer
manifest identifies this candidate.

The existing transformer reproduces both kernels from their corresponding
fragments. The existing ABI audit reports the same 1,740 named backing bytes
per PE. Full-layout reduction-model authentication and exact selection of the
four full-kernel owners 0/41/519/999 both pass. The other 996 assignments remain
stubs. This selected grid must never execute.

## Actual test target and results

The reviewer read the complete generator, candidate test module, math fragment,
and inherited mathematical source tests. `VariantSourceShapeTests.setUpClass`
reads `candidate-v1/source/kernel.csl`; it does not read the old hardcoded
fragment. The loaded source was independently hashed and equals the candidate
kernel SHA above. All eight inherited assertion methods are unchanged.

The independent run passed 34 tests in 1.680 seconds, including those eight
source checks, eight unchanged consensus-model tests, exact byte/inventory and
ABI checks, and the 110 integer bit-pattern subcases. Only the test that creates
a fresh temporary candidate tree was excluded from this read-only review.
The existing parent-run record reports all 35 tests passing, including that
regeneration test. The 110 subcases are part of one test, not 110 additional
top-level tests.

These tests inspect source or execute host models. They do not execute CSL or
prove the behavior of a compiled f32 argument/return boundary.

## Mathematical and diagnostic invariants

The helper body remains:

```csl
if (!pilot_regular(value)) { pilot_error(); return 0.0; }
return value;
```

Its frozen bit predicate accepts both signed zeros and all normal finite
binary32 values. Those inputs must return unchanged bits. Nonzero subnormals,
infinities, and NaNs must return positive zero and call `pilot_error` exactly
once. The counter increments only when below 65,535; values already at or above
that threshold remain unchanged. The integer model exercises 22 explicit bit
patterns at five counter states, including signaling NaN patterns and values
above the counter threshold, without converting those patterns through Python
floating-point arithmetic.

All callers, arithmetic expressions, separately rounded add/multiply operations,
projection order, positivity checks, termination rules, scalar recording,
snapshot commit guards, and collective transitions remain byte-identical.
In particular, inspection in `pilot_reduce` still precedes construction of the
three collective lanes, so a local sanitization fault is included in the error
lane before that collective starts. No callback, task, or native helper was
outlined. Checkpoint work remains deferred; two updates prove no convergence
claim.

## Remaining compiler and measurement risks

The `pilot_inspect` / `pilot_regular` / `pilot_error` helper chain contains no
explicit DSR operation, arithmetic scratch access, asynchronous operation,
recursive call, or escaping local pointer. The only helper-side state mutation
is the existing diagnostic counter. This makes the isolated source change
straightforward to evaluate, but does not establish the emitted call ABI.

A real function call can change register allocation, spills, stack demand,
code placement, and execution cycles. Its f32 argument and return must preserve
normal and signed-zero bits and must not sanitize a subnormal or NaN before the
frozen predicate records the error. Source tests cannot verify these target
properties or prove preservation of resources live across the new call.

Measure the entire allocated object footprint against the original pilot,
including the newly emitted helper and any data/BSS change. A smaller callback
or a new function symbol alone is insufficient. Raw ET_REL allocated totals
are not linked endpoints or exact overflow estimates. No byte saving is
predicted by this review.

All four selected linked images must satisfy the existing prospective static
gate, with allocated endpoint at most 48,128 bytes, before considering a
separately scoped full-grid qualification. Selected-grid fit would establish
neither all-1,000-image fit nor dynamic stack safety. Any later solver or
performance claim still requires qualified full-grid execution and the
unchanged numerical/protocol audits. Follow the preregistered decision rules;
this source review provides no authority for additional ablations or retries.
