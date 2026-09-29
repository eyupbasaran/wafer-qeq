# E2 native source feasibility — no implementation or launch admission

Prepared 29 September 2026 in the authorized two-hour **local** E2 phase,
T0 19:39:54 UTC, hard end 21:39:54 UTC. This work reads preserved source and
evidence. It does not construct a factor, solve a numerical system, compile CSL,
contact a VM, modify GitHub, or implement a native operator.

Status at draft: **SOURCE_EXTENSION_IDENTIFIED; FIT, FACTOR_TRANSPORT, COMPILED
ARITHMETIC AND PERFORMANCE UNRESOLVED**. New CHO factor measurements may be
added only from root-released saved factors after timed host work has stopped.
The documents here are a design dossier, not a runnable candidate.

## 1. Exact parent and comparison

Parent source directory, relative to the workspace root:
`continuation_research_20260928/selective_accumulation_v1/candidate-selective-v1/source/`.
Its `kernel.csl` and `hypersparse_spmv/pe.csl` implement ABI30 policy1. Both
future Jacobi and FSAI arms must retain this H policy: ordinary SDK-style Hp,
parallel-Neumaier Hq, physical `h_mode=0` for both. Logical purpose is separately
latched before READY by `latch_accumulation(epoch, pilot_status[22])`.

This is the fastest preserved accepted CHO frame0 policy, not a proof of best
policy on frame7. ABI29/all-compensated is an integration reference; defeating
only that weaker implementation would not establish practical superiority.
Any new factor dispatcher, diagnostics, timing and error scaffold must be
matched in the new Jacobi control. An untouched old frame0 binary is not a
frame7 comparator. All-ordinary full solve is not an already-qualified switch.

Geometry is **width=5, height=7**, 35 owners, three solver rows per owner:
`owner=5*y+x`, atom rows `3*owner + {0,1,2}`. Array shape `[7,5,...]` must not be
mistaken for width7. CHO original atom order is the selected E2 ordering; no
factor computed under another ordering may be transplanted.

## 2. Actual controller extension points

These references name functions/phases in the preserved `kernel.csl`; no code
change is made here.

| Existing site | Existing action | Required FSAI design change |
| --- | --- | --- |
| `pilot_start`, phase100 then0/1/2 | q=0; r=-P2(chi); residual norm; B positivity check | Preserve common cold start and scalar arithmetic. Validate actual factor separately; do not require every w component to be positive. |
| phase2 then3 | Copy B into z; SUM(B) gives d; positive d required | Charge G*1 and GT*(G*1); preserve actual FP32 w; SUM(w) gives finite positive d. |
| `pilot_begin_precondition` / `pilot_b_times_r` | Set restart flag; z=B*r; SUM(z) at phase4 | Start distinct G and GT stages; y=GT*(G*r); preserve r; only then launch phase4 SUM(y). |
| phase4 | c=SUM(z)/d; z=z-B*c | z=y-w*c using persistent actual w, same separately rounded scalar operations. |
| phase5 | rho=DOT(r,z); restart p=z or p=z+beta*p | Unchanged; input r must still be live. |
| phases6/7/30 | P2(p), release, launch Hp | Unchanged H selector and ownership/transpose lifecycle. |
| phases8/9/10 | DOT(p,Hp), project v, denominator, q/r update | Unchanged; factor scratch cannot overwrite p/q/r while live. |
| phases11/12/13 | P2(r), residual trigger, periodic/cap checkpoint | Unchanged period16, tolerance, cap and trigger. |
| phases20/21/31 then Hq | P2(q), actual Hq operand, compensated Hq | Unchanged. Saved pre-P2 snapshot is NOT the Hq operand. |
| phases22/23/24/25/26/28 | Fresh residual, neutrality, common decision | Unchanged independent acceptance obligations. |
| phase101 | Terminal reason consensus and return | Factor epochs must be drained and counters consistent before this state. |

The existing cold native startup is **not** the E1 host model's unconditional
initial Hq checkpoint: native r is formed analytically for q=0; its zero-RHS
path separately enters a true checkpoint. Preserve a matched native startup
and state this distinction; do not borrow E1 H counts or bitwise trajectories.

For P completed preconditioner applications, the unoptimized FSAI contract is
`factor_products=2*P+2`, including setup-w. Each successful application has
G input/middle/output provenance followed by GT completion before scalar SUM.
The future source must prove a factor-epoch cap from the controller and retain
explicit failure counters; the H-epoch cap cannot silently count factor calls.
No unimplemented shortcut for the all-ones setup operand is credited.

## 3. Arithmetic contract

`research_redteam_v1/fsai_fp32_v1/ops.py` defines the host factor action:
canonical sorted CSR, ascending column order, +0 initial sum, separately
rounded FP32 product then left-to-right FP32 add. GT uses the **same stored
FP32 coefficients**, transposed and sorted, not independently rounded values.
Its `w=GT(G1)` may have negative components; only finite valid action and
positive finite constrained denominator are required.

Native `pilot_add`/`pilot_mul` pass each result through noinline
`pilot_inspect`; this is source scaffolding, not qualification of newly
compiled factor arithmetic. `hq_add`/`hq_multiply` use explicit DSR operations
but share DSRs with H/SUM; exporting/reusing them would be a new reviewed code
change, not a free safe helper. The first factor implementation must specify
fused/unfused behavior, subnormal/signed-zero policy and accumulation order,
then qualify it with cancellation, overflow/nonfinite and transpose cases.
Different H/SUM association means host endpoint success is not native success.

## 4. Concrete feasibility finding

The current H transpose is a one-source/one-destination **permutation**, not
an arbitrary sparse gather. Factor rows can need multiple remote owners.
There is no source-supported drop-in call that presently applies G or GT.
The narrowest plausible extension is serialized use of the existing SDK
`message_passing` import, with a new declared factor schedule and a strictly
separated completion discriminator. This avoids assuming a new router, but
still requires real schedule/dispatcher/code/lifetime implementation and
qualification. `COMMUNICATION_SCHEDULE.md` records the exact old resources.

In particular, local task22 is already shared by MP completion and allreduce
STATE_ENTRY. The allreduce calls `f_external_completion()` only in STATE_DONE;
the wrapper consumes only TRANSPOSE_PAYLOAD completions. A factor packet
arriving outside a new correctly guarded factor phase could fall through into
a stale allreduce callback. A second independent task22 binding is invalid.

`MEMORY_LIFETIMES.md` records the actual buffer live ranges. The old policy1
linked maximum is43,264B, leaving4,864B below the48,128B reserved limit. This is
an old-image fact, not a new-fit claim. No new code/route/stack cost is known.

## 5. Gate ledger and required next artifact

| Gate | Present status | Required evidence before promotion |
| --- | --- | --- |
| Strong control identified | PASS_SOURCE_ONLY | Rebuild/requalify both new frame/arm identities; same policy1 and instrumentation. |
| Controller insertion point | PASS_DESIGN_ONLY | Explicit factor state machine, count cap, no concurrent H/SUM/MP. |
| Exact CHO factor topology | PENDING_ROOT_SAVED_FACTOR | Hash-bound read-only inspection; no reconstruction or solve in this worker. |
| Message schedule | UNRESOLVED | Root-released demands; schedule words/tags/IDs/callbacks and source proof. |
| Buffer lifetimes | MAPPED, ALIASES_NOT_ADMITTED | Implemented last-use/drain proof; code and hidden library resource accounting. |
| New linked fit | UNRESOLVED | New actual ELF/load/section/task-table audit for every compute and auxiliary image. |
| Factor scalar arithmetic | UNRESOLVED | Fresh compiled qualification, exact coefficient/transpose/w readback. |
| Numerical endpoint | NOT_RUN | Independent original-H32 endpoint gates, full custody. |
| Cost / reuse / publication | UNRESOLVED | Matched accepted cycles; separately charged host construction/load; actual native sequence for reuse. |

Possible phase verdict is at most GO_TO_COMPILE_REVIEW, STOP_NATIVE_VARIANT or
UNRESOLVED. Falling H/SUM counts alone do not resolve schedule or timing costs.
An eventual single cold frame7 pair tests a mechanism; it cannot establish
cubic history, device-resident sequence reuse or setup amortization.

## 6. Known old bounds versus unknown new bounds

Old exact CHO compile adapter reserved1200s compiler and1680s full operation.
Old exact selective runtime reserved3600s simulator inside4800s full custody;
independent scientific audit was separate. The policy1 measured wall near460s
was one old observed duration, not an FSAI bound. New factor code, payload,
readbacks, termination/publication/retrieval and current guard identities need
a fresh reviewed operation bound and new user-authorized window. No remote
action is authorized by this dossier and no two-H extrapolation is used.

## 7. Source receipt

Workspace root: `C:/Users/eyupa/Documents/Cerebras 2/`.
All source hashes below were read from preserved files; these files were not
edited. `SOURCES.json` gives exact paths, SHA256 and byte sizes. Function names
and symbols above, not comments that happen to say “uncompiled”, identify the
reviewed source. Actual old admission supplies the historical compiled status.
