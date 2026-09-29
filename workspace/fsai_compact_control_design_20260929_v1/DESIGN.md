# E3d: one shared factor-continuation controller

## Outcome and hypothesis

**One uncompiled candidate; no measured memory saving.** The E3c integrated
ABI31 source failed the link-memory gate. The exact failed image's overflow
size and owner attribution are unavailable. This design tests the hypothesis
that sharing the new factor controller's synchronous progression can reduce
its code footprint enough to justify one full-image compile gate.

This is not a repeat of scalar/short-vector `noinline` sweeps. Four transition
handlers now return continuation tokens instead of directly calling subsequent
handlers. A single `noinline fsai_dispatch` loop owns those continuations, so
each progression handler has **one source callsite**, shared across the three
host entries and two completion hooks. No new task, queue, color, array, overlay,
host-device transaction, or numerical operation has been introduced.

The one boundary is not evidence of a single machine-code copy: compiler
specialization, internal leaf inlining, spills and frame costs remain measured
obligations. In particular, `fsai_error`, regularity checks, multiply and add
still have multiple source uses *inside* the shared region. No savings are
assigned to these uses or to source-line counts.

## Exact source lineage

- Direct parent: `fsai_native_compile_20260929_v1/candidate-v2`, manifest SHA256
  `97f1dbb049228654399d5101dbadc393f8a1909f076187dfc4185342e4a13dba`.
- Candidate: `candidate-v1`, manifest SHA256
  `0cf7dacdef2e7db3cac7db07711a40ba8bd2af08b2765ca5478ca36de8ea578b`.
- 80 source files, **only `kernel.csl` changed**. The other 79 files, ABI table,
  factor payload, layout, matrices, all 35 G/GT initializers and library copies
  are byte-identical. The ABI number stays 31 because the external contract is
  unchanged; the source manifest identifies this distinct implementation.
- Inherited `generator_sha256`, `engine_sha256` and `failed_v1_manifest_sha256`
  fields name historical construction inputs, not this candidate's final kernel.
  `sources`, `direct_parent_manifest_sha256`, `revision_generator_sha256`, and
  `dispatcher_sha256` are the current revision identities.

## Synchronous versus asynchronous control

```text
factor_packet / factor_setup / factor_apply -- ENTER --+
MP-completion hook ------------------------ MP_DONE --+--> fsai_dispatch
AR-completion hook ------------------------ AR_DONE --+       |
                                                            +--> next local step
                                                            +--> ONE async start
                                                            +--> finish / error

next async completion arrives later through the EXISTING MP / AR task
```

Source callsites before/after (not executions or byte savings):

| Progression handler | Before | After |
|---|---:|---:|
| `fsai_enter` | 3 | 1 |
| `fsai_begin_phase` | 2 | 1 |
| `fsai_phase_join` | 2 | 1 |
| `fsai_begin_product` | 2 | 1 |
| `fsai_finish` | 4 | 1 |
| `fsai_evaluate` | 1 | 1 |
| `fsai_external_completion` | 1 | 1 |
| `fsai_barrier_done` | 1 | 1 |

The complete before/after graph is `audit-v1/call-graph.json`. The dispatcher
uses only stack/register-local `action` and `product_kind` values. It is not
an asynchronous task runner and does not spin waiting for a packet. The closed
action graph takes at most three synchronous dispatch iterations per entry:

- ENTER -> BEGIN_PRODUCT -> ready MAX -> return;
- MP_DONE -> JOIN_PHASE -> phase SUM -> return;
- AR_DONE -> BEGIN_PHASE -> MP start -> return, or idle-role JOIN_PHASE;
- AR_DONE -> EVALUATE -> arithmetic SUM -> return;
- AR_DONE -> BEGIN_GT -> BEGIN_PRODUCT -> ready MAX -> return;
- AR_DONE -> FINISH -> unblock, or bounded error/unhandled return.

`BEGIN_GT` sets the local product kind to 5. Initial ENTER uses the exact old
kind canonicalization (5 if equal to 5, otherwise 4). No request selector is
read a second time from host memory. No mutable global continuation is added.

The old negative fast paths are explicit: factor MP dispatch is skipped unless
factor state is 2; factor AR dispatch is skipped when state is 0. These match
the old handlers' first predicates, so normal H/solver events do not invoke
the new out-of-line dispatcher. This preserves source behavior, **not a claim
that the compiler emits identical old-path instruction timing**.

## Invariants retained, not simplified away

1. The common ready MAX still agrees epoch/kind/purpose/mode before traffic.
2. All 21 scheduled phases and every phase SUM remain, including idle owners.
3. Exact two-word tags, fixed five-word application packets, poison fill,
   normal-or-zero operand checks, duplicate detection and final masks remain.
4. A physical receive counts even when content is invalid; sticky error and
   first-error epoch/phase/code preserve the old drain/failure behavior.
5. MP ownership remains with `MP_COMPLETE` and the imported AR's STATE_DONE
   external-completion hook. Invalid ownership starts no second collective.
6. G evaluates only after its final phase join; middle is copied into input
   only after its arithmetic join; GT starts within the same host launch.
7. Exact canonical CSR order, +0 start, separate explicit `@fmuls` / `@fadds`,
   normal-or-zero restriction and all arithmetic witnesses are unchanged.
8. Q1 retains cache readback between four host launches. Q2 retains setup/apply
   input-middle-output triples, setup w, latest y and every phase counter.
9. Product cap remains four; this is **not integrated FSAI-PCG**. Original H and
   Jacobi solver paths remain. Existing numerical/timing definitions are frozen.

The old imported AR task calls `f_external_completion` only in STATE_DONE,
then falls through to its own completion when unconsumed. That source is
unchanged. Missing callbacks still require a future bounded timeout/failure,
not retry. Arbitrary SDK-header corruption, arbitrary task injection, or an
incorrect external sender's packet length remain outside the closed-sender
proof; this rewrite does not repair or expand that proof.

## Storage and call-frame obligations

`audit-v1/buffer-ledger.json` inventories all **49 historical ABI30 images**,
10,067 allocated object records (aliases are not summed), 297 source-visible
global declarations, every new fixed array and all 35 owner-specific CSR
extents. It conservatively retains old storage for the entire session. No old
scratch is donated to FSAI and no new witness/cache is overlaid or removed.

The unchanged factor-array ceiling is 1,942 B/PE. Historical ABI30's maximum
static endpoint is 43,264 B; the gate remains 48,128 B with 1,024 B reserve.
Thus 4,864 B parent headroom minus 1,942 B is a **2,922 B planning remainder**,
not new compiled headroom, an overflow measurement, or a stack bound. The
maximum parent image and maximum factor owner need not be the same PE.

All source-visible declarations are unchanged. The new control tokens are
constants, not new source `var` allocations, but their lowering can still add
code, literals or tables. Call arguments, return addresses, register spills,
compiler frames, SDK storage, alignment and callback unwind behavior must be
checked on newly emitted artifacts. Parent `noinline pilot_reduce` already
launches AR, but that historical pattern does not validate this new call graph.

## Local checks and their limits

18 top-level same-author tests pass, including an invoked six-test inherited
source-contract suite. They verify exact inventory, invert the full change
certificate back to the parent, separately normalize the allowed continuation
substitutions, retain numerical/check bodies, keep all globals and exports,
match the action graph to actual handler returns, prove the closed graph's
three-step bound, and reject three source mutations. The generator rebuilds
the exact candidate in memory. All 497 frozen E3b/E3c evidence files verify.

One test-authoring error was corrected without changing the candidate; see
`TEST_HISTORY.md`. No test interprets arbitrary CSL, models the SDK scheduler,
or executes floating point on a PE. These checks are not an independent
external review, compiler acceptance, runtime equivalence proof, fit proof,
numerical qualification, or performance result.
