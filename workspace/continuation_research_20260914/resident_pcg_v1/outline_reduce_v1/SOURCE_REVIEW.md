# Independent source review: outlined `pilot_reduce`

Verdict: **source-only ablation is suitable for one controlled compile diagnostic**.
Compiler acceptance, memory savings, linked fit and runtime correctness remain
unproven. This review made no compiler, network or simulator invocation.

## Reviewed candidate

Use `candidate-v2`, whose complete manifest has SHA-256
`8b8dbb8a57eb3cf6311672ef8bf1520876464a13168e619f4e455de4bcc79b73`.
The incomplete `candidate-v1` is preserved and excluded from this verdict.

- Kernel: 43,561 bytes; SHA-256 `dfa3f982f02d8a226a99e953050e6f6b485af94931a71ae5670e6b2d94e72ed2`.
- Fragment: 16,372 bytes; SHA-256 `54a5cb18e85b23a9657282889ed9c8e8958dfe2b98aeeae99b3abd21f1f01651`.
- Independently rehashed all 1,010 source files against the manifest and compared
  them with the preserved paired-pilot source. Only `kernel.csl` differs.
- Removing the single nine-byte `noinline ` insertion restores the original
  kernel and fragment byte-for-byte. No helper body or callsite changes.

The only source change is:

```csl
noinline fn pilot_reduce(slot: u16, value: f32) void {
```

The generator's corrected authentication retains the original full-layout
reduction-model pins and verifies the exact full-layout-to-selected-layout
transformation. It also pins the unchanged native modules. It does not substitute
the stub layout into the numerical model's full-layout pin set. The earlier
generation failure is recorded; its partial output is not overwritten.

## Arithmetic, protocol and ABI

All expressions, separately rounded operations, checks, status transitions,
observation writes, timestamp positions and exports are byte-identical after
reversing that keyword. The seven exports and 1,740 bytes of named backing remain
unchanged. Existing source tests were independently applied to the actual v2
kernel through a subclass reading that kernel, rather than the ancestor's
hard-coded `SOURCE` path: **8 source checks and 8 consensus-model tests passed**.
These cover finite-error propagation, zero-norm handling, pre-H common checks,
snapshot commit order, negative square-root checks and uniform terminal status.

`pilot_reduce` stores its packet in persistent `collective` storage before calling
allreduce. No address of its scalar arguments or locals escapes. Allreduce is its
last statement; that module initializes persistent state and activates a task,
without directly invoking the completion callback. No synchronous recursion is
introduced. Task definitions, callbacks, asynchronous flags and DSD instruction
order are unchanged.

A real call boundary can change register allocation, spills, call-stack demand
and cycles. Source equivalence does not establish task-scheduling or stack safety
for the emitted program. The existing runtime and numerical audits remain
required after full-layout qualification. A static reserve is not a stack proof.

## Measurement decision

The previous paired objects place most added code inside `barrier_done`, while
an emitted `pilot_reduce` body coexists with very few explicit code relocation
references. This supports a controlled test of forced outlining; it does not
measure inline-copy counts or predict savings. `noinline` prohibits inlining at
callsites under the documented language contract. It does not guarantee a
smaller executable or cheaper execution.

Do not outline the whole callback as a presumed remedy. Moving its large body
across one boundary may leave internal duplication unchanged.

After the single selected compile:

1. Compare authenticated matching-owner objects and any linked ELFs. Report
   code, data, BSS, helper sizes and call/stack evidence separately. Object sums
   are not linked endpoints, overflow amounts or required-saving estimates.
2. If linking fails or the unchanged **48,128-byte linked endpoint gate** fails
   on any selected owner, stop before runtime. A measured reduction is a bounded
   compiler finding, not solver fit; a small saving alone does not settle fit.
3. If all four selected owners preserve exact matrix/observation ABI and pass
   that gate, the next qualification is a separate full 1,000-image compile and
   audit. Four selected PEs cannot establish all-PE fit.

The selected grid contains 996 stubs and **must never execute**. No result of this
compile-only ablation establishes solver convergence or scientific performance.
