# Long-window decision: full 3,000-row cold QEq

28 September 2026. The parent reports explicit user authorization through
**29 September 2026, 17:00 Europe/Istanbul (14:00 UTC)**, with advance notice
before starting. This is an independent local evidence/source review. No
network, VM, compiler, SDK, solver, reference calculation or package operation
was performed, and no frozen code was edited.

## Recommendation

**Proceed with one unchanged ABI27 dense-exchange cold-3000 attempt after the
actual launch checks pass.** It is the most informative ready operation for this
window. The main question is whether the compiled full resident solver reaches
an independently accepted endpoint on the actual 3,000-row water frame, rather
than only passing operator tests or a small-system regression.

This is a validation milestone, not a prospective speedup or publication claim.
The accurate SDK-derived two-H implementation remains faster than the custom
dense and sparse implementations. The SDK full-3000 resident path still lacks a
fitting build; the pruned attempt failed linker memory limits. FSAI and history
acceleration have useful host evidence but no equally ready native integration.
Repeating CHO105, tuning its sub-10% gain, or inventing an intermediate dataset
would answer a weaker question. A new major solver implementation would spend
this window on integration rather than the missing full-size outcome.

The earlier `dense_launch_readiness_v1/READINESS.md` predates the final local
admission and outer-source closure. Its scientific caveats remain valid, but
its first, second and fifth missing-work items now have retained artifacts:
the actual compile admission, reviewed outer adapter and synthetic glue tests.
They should not trigger another infrastructure rewrite or repeat test cycle.

## Runtime bound

Prefer a **fixed 61,200-second (17-hour) driver/runtime bound**, provided the
whole prospective `R + 1,635` reservation still fits at actual admission.
This totals **62,835 seconds, or 17 hours 27 minutes 15 seconds**. The driver
bound includes constructor/load, initial readbacks, solver work, terminal
readbacks and SDK stop; it is not 17 hours exclusively of H products.

For the 14:00 UTC deadline, strict latest launch-admission times are:

| Fixed runtime cap | Whole reservation | Must admit before 28 September UTC |
| --- | --- | --- |
| 17 hours | 17 h 27 min 15 s | 20:32:45 |
| 16.5 hours | 16 h 57 min 15 s | 21:02:45 |
| 16 hours | 16 h 27 min 15 s | 21:32:45 |

These times are arithmetic limits, not preferred start times. The clock read
during this review was 19:56:36 UTC; preparation/observation consumes the
remaining margin. Root should choose the cap once, before freezing the actual
operation, and require the exact whole-operation fit again before launch. If
17 hours no longer fits, choose a shorter declared cap before launch rather
than extending or resetting a running operation. Do not consume the reserved
retrieval/termination margin to obtain extra scientific work.

### What supports trying, and what does not

The closest actual dense-natural two-H runtime completed cleanly in
2,200.027926 seconds. Its first post-start read waited approximately 1,817.221
seconds for asynchronous work, setup and transfer. Device intervals include
89,050 cycles to first-H entry and 394,442 between H entries. Those are useful
planning observations, not a full-solver throughput measurement.

The matched geometric **host** all-Neumaier cold screen accepted an endpoint
after 52 updates and 57 H products. It modeled the represented matrix,
permutation, row accumulation and collective association, but used host
division/square root and did not establish native equivalence. The same counts
also appear in synthetic fixtures. The 12.98-hour cycle-scaled scenario combines
these separate observations; it is neither an observed native trajectory nor
an upper bound. Resident scalar reductions, callback behavior, simulator event
throughput and readback cost remain uncertain. The 17-hour cap gives a plausible
opportunity to finish, not a defensible probability or guarantee. Reaching the
unchanged 200-update/400-H caps could take much longer than this window.

## Existing readiness and genuine risks

- The preserved 1,000-owner build and all initialized matrix objects have been
  joined to actual compile receipt/ACK evidence. Its largest low-memory/load
  endpoint is 46,000 bytes under the 48,128-byte gate. This establishes static
  fit; dynamic stack use and resident callback liveness remain unproved.
- The actual admission is SHA
  `b03119a35a18662d3266cf237ad3048d60cbfb104b73fcbfa7eb1bc190bd0ef6`.
  The outer source freeze is
  `c1a008dcfff30e1dd647c98ee0a5f2738e5cc0c72512eacacbeb51ea307c67af`.
  Source review and 45 Windows synthetic groups passed; this is not actual
  Linux process/signal qualification.
- A current boot/guard/process census, exact fresh operation/binding, actual
  2,047-file scientific payload plus nine-file envelope, archive/resource caps
  and exclusive launch intent still require root's normal launch checks. These
  are actual-operation admission conditions, not reasons to edit the solver.
- Native arithmetic may alter iteration counts or stall near the fixed
  tolerance. Positive native curvature is checked during execution; host
  success is not a mathematical SPD certificate for every future trajectory.
- A callback/collective stall, simulator fatal, runtime memory problem, log or
  trace limit, incomplete readback/stop, or custody failure can invalidate the
  operation independently of an apparently small residual. Preserve that
  outcome. Do not weaken the controls to obtain a completed-looking result.

No presently identified source blocker requires another compile. Admission
failure must stop this attempt before launch; an uncertain launch must be
resolved by observation of its exact identities, never by a blind retry.

## Use existing QFP records for observation

The frozen kernel already emits root-only progress records:

| Record | Meaning |
| --- | --- |
| `QFP R 1 27` | Resident pilot started after cold setup |
| Event 2, value `2*epoch + mode` | H entered; mode 0 is Hp, mode 1 is Hq |
| Event 3, same encoded value | H completion callback reached |
| Event 4, value K | Update K completed |
| Events 6 then 7 | Low/high 16 bits of explicit-check residual eta |
| Event 5, value `4*C + outcome` | Checkpoint C: 0 restart, 1 candidate, 2 cap, 3 zero-RHS failure |
| Event 8, value reason | Terminal path entered |
| Event 9, value reason | Terminal consensus callback reached before unblock |

Use bounded, read-only observations of the existing logs and exact owned
processes. Preserve observation time and full available records. QFP text alone
does not supply exact per-H wall timestamps; buffered output and polling can
distort inferred latency. Keep host estimates separate from device cycle
measurements. A terminal QFP record is not a completed readback or accepted solve.

After a few completed H operations, update the scheduling estimate from the
observed native progression instead of treating the two-H extrapolation as
fixed truth. After explicit checkpoints, report actual K/H/C and decoded eta,
including restarts and any plateau. This is diagnostic information, not a new
stopping tolerance, a convergence proof or permission to retune the policy.

## Stop/continue policy

1. Continue the single unchanged operation while its owned processes remain
   healthy and the predeclared runtime/resource limits hold. A slower-than-host
   iteration count alone does not justify replacing the experiment midstream.
2. No new QFP line is a reason to inspect process health and the current stage,
   not proof of a hang. Before event 1, startup/setup may still be active. Inside
   H, a long operation and output buffering are possible. Do not add an arbitrary
   short no-progress timeout after observing slow progress.
3. On native terminal reason, let the existing driver finish full readback and
   stop. Then retrieve, verify custody and run the unchanged independent audit.
   Reasons 2/3/4 remain cap/error/zero-RHS nonacceptance even with clean transport.
4. On confirmed fatal/protocol/resource failure, or the fixed external cap,
   preserve logs and existing source/owner state using the reviewed bounded
   termination/recovery path. Report an incomplete or failed run truthfully.
   No warm endpoint, cap/threshold change, source change or automatic rerun.
5. If progress makes completion unlikely, notify the user with the observed
   counts and uncertainty. Do not claim the forecast proves nonconvergence.
   With no better ready operation competing for this already-authorized slot,
   healthy progress may continue to the fixed cap. At the overall deadline,
   launch no new science and complete only authorized preservation/recovery.

## Claims if it succeeds

A clean reason-1 result, exact raw/source/build/custody joins and independent
endpoint pass would establish **one complete cold resident QEq solve on this
represented 3,000-row frame in the SDK simulator**. Required gates remain online
eta <=5e-7, independent original-order projected residual <=1e-6, maximum charge
error <=1e-6 and scaled neutrality <=2^-24. Initial q is zero; the only uploaded
method input is chi/B. The immutable KKT reference stays local and posthoc.

Report the actual update/H/checkpoint/restart counts and the frozen whole-solve
root cycle bracket, with its exclusions. Exact first-Hp and final-Hq replay and
conditional scalar checks remain narrower than a proof of every intermediate
recurrence. Loaded CSR readback remains prefix-only despite complete compiled
initializer proof. One accepted frame would not establish scaling, physical
hardware performance, a better partitioning algorithm, fastest QEq or publication
readiness. It would remove a substantial missing feasibility result and provide
a real starting point for later fair full-solve comparisons.

## Evidence inspected

- `dense_launch_readiness_v1/READINESS.md` and the final outer source review.
- `dense_admission_tools_v1/PUBLICATION_CLOSURE_V1.md`.
- `dense_runtime_tools_v1/{DESIGN.md,window.py}` and previously reviewed freeze.
- `continuation_research_20260926/GEOMETRIC_COLD_HOST_OUTCOME.md`.
- `continuation_research_20260926/RECOVERY_RESULT_20260928.md`.
- Preserved dense-natural `logs/runtime.status.json`, `logs/runtime.stdout`
  and `operation.json` (two-H operation only).
- Frozen resident kernel QFP/controller code and ABI27 portable/readback and
  endpoint-clock contracts; no execution of those scientific components.
- 28 September decision records, failed pruned full-SDK compile and accepted
  CHO105 endpoint evidence, used with their distinct scopes preserved.
