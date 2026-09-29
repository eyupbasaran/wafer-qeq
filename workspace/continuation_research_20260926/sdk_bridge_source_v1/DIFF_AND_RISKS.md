# Continuous SDK ordinary bridge: local source handoff

Use **candidate-v2**. candidate-v1 remains preserved; it preceded the requested
separation of geometry `params` from full `compiler_params` and the corrected
scope comments. Neither candidate has been compiled or run.

## Exact scope

`derive.py` authenticates the retained seed-0 initializer manifest
`fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d`, checks the
closed source inventory, copies all files, and changes only:

- `source/kernel.csl`: external immutable session config is separated from an
  internal epoch config; BOOT/SETUP establish one cold start; ordinary epochs
  1 and 2 run internally; both outputs and historical protocol fields are
  retained; setup uses O(1) guards plus mandatory offline full initializer
  proof; shared clocks and explicit session counters are added.
- `source/layout.csl`: export declarations only. The 1,000 tile assignments,
  ownership parameters, compile parameters, routing and mapping are untouched.

All **1,000 matrix modules**, native `hypersparse_spmv/pe.csl`, native layout,
transpose protocol, ownership layout and allreduce implementation are copied
byte-for-byte. Matrix packing/emission is not rerun or changed. The existing
source-level ordinary arithmetic, partial sums, transport and per-call resets
remain intact. The retained Kahan implementation remains in the native file;
the sole native call site passes literal mode 0, and the wrapper never enters
Q_READY. An unexpected Q_READY callback records a failure.

`kernel.csl.diff`, `layout.csl.diff` and reversible `patch-log.json` describe all
edits. The copied `source/source-manifest.json` is historical ancestry data;
**candidate-v2/manifest.json is the authoritative new source inventory**.
Its initializer records retain each owner, module and all nine array identities.
Do not use an old manifest or admission to authorize this changed wrapper.

## Local checks performed

Seven host-only tests passed in `tests-capture-v1`, exit 0, 0.491 s wall:
exact deterministic derivation and reversal; closed file/initializer inventory;
unchanged native and transpose function bodies (apart from explicit counters);
fixed inputs and output copy before DONE; common clock and failure-transition
source checks; all new exports; and an abstract success/common-error protocol
model. The model checks fourteen success collectives and at most two native
entries. It is not a CSL interpreter or proof of asynchronous execution.

Root separately prepared the bound two-vector input fixture and local-only
gamma117 oracle. No oracle is part of this source tree. No controller/custody
file, existing source, candidate or admission outside this directory was changed.

## Risks and admission blockers

1. **Compiled fit is unknown.** The retained ordinary/Kahan build's worst static
   endpoint was 43,616 B. The new wrapper has more historical arrays, pointers
   and code. Removing static scans may offset some code, but no memory saving
   or fit is assumed. A new full compile and all-owner initialized-ELF/memory
   proof are mandatory. The manifest includes all ten `compiler_params`.
2. **Repeated ordinary native execution is source-supported, not demonstrated.**
   Retained reset paths clear sums, buffers/flags, router state and counters.
   Existing accepted seed-0 evidence covers one ordinary call only. The unchanged
   native completion guard must actually retire all transfers before the next
   READY/reset path reuses DSRs and message-passing state.
3. **Error decisions must remain collective.** A failed shared setup stops all
   PEs before native work. A shared READY/transpose failure drains the planned
   control path. The first DONE transition uses its common receipt, rather than
   a PE-local late check; any late error reaches the next READY agreement before
   epoch 2's native entry. Unexpected missing callbacks or transport hangs still
   require an outer bounded supervisor. Local tests do not prove their absence.
4. **The new static trust boundary is explicit.** Runtime semantic matrix scans
   are omitted. Full host fixture/source/ELF proof must establish all coefficients,
   indices, immutable counts and ownership before every runtime. Arbitrary
   post-admission corruption of that static state is outside this policy. Dynamic
   outputs and full historical protocol checks remain mandatory.
5. **Instrumentation has a cost.** Both output triples are retained before the
   respective DONE reduction. First-epoch protocol-history copying is between
   calls inside the root bracket; final history copying follows its endpoint.
   Root total is therefore an instrumented continuous implementation cost, not
   pure SDK SpMV latency. Device transpose and reset costs stay inside it.
   Additional per-call root and per-PE clocks are diagnostic only; ordinary
   transport and row arithmetic overlap and are not separable by those clocks.
6. **No runtime audit has been implemented here.** `ABI.md` supplies precise
   success expectations. Old one-chi protocol/status checks cannot simply be
   relabelled. A fresh driver/auditor must retain both epochs, enforce exact
   counts, use the separately bound numerical oracle and join real custody.

This is a bounded wrapper implementation, not a change to the established SpMV
algorithm. A native pass would supply the missing two-input established-baseline
operator bridge. It would not demonstrate a converged full QEq solve, physical
hardware performance, general scaling or a publication-ready result.

## Identities

- candidate-v2 manifest: `4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8`.
- candidate-v2 kernel: `b0d5f2ee279f3c59d1f5f096b59114f8e70f600020d28efd6f03615c77f9e5e5`.
- unchanged native module: `cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b`.
- generator: `3a1a0a0141b59f3a95c62ff207e1f8a9da8f2957a5157b5f6d12fe7e07808498`.
- test source: `ea3eff6486b49cf7446a42fb059284c38644cc45c1f97176f38a636509b5f56b`.
- successful test capture result: `cdc48c9f511d2cd9904f1448f3d9ee32da36162462f2e5dae51c52704314649c`.
