# Faster simulator development

This directory tunes **host turnaround**, not the scientific algorithm. It
never changes the frozen compiled program, represented matrix, or input vector.
Old experiments and source files remain intact.

## Two separate validation paths

| Path | Reads | Acceptance |
|---|---|---|
| Full qualification | All seven original fields on all 1500 PEs | Original Hp, SUM, recurrence and timing gates |
| Compact development | All-owner inputs, status, q/r and local SUMs; root scalars and clocks | Exact retained-state match to a separately full-qualified run |

The compact schema omits H internals and nonroot scalar/timing checks. It cannot
pass the full auditor and must never be described as fresh full qualification.
It reduces the SDK's widened wire payload from 703500 to78217 words (88.88%).
That percentage is **not** a measured runtime reduction.

## Thread setting

The existing AWS VM exposes4 logical CPUs on2 physical SMT cores. The original
SDK default was5 simulator threads. `pilot_driver_t2.py` changes exactly one SDK
constructor argument to request2 threads; readbacks and science are unchanged.
Do not increase thread count blindly or assume more threads means more speed.

`compare_full.py` verifies exact build/input equality, rechecks both complete
receipts, checks actual simulator thread settings, and reruns the original
numerical/timing audit before reporting host-time ratios. Each setting currently
has one observation; no statistical significance or WSE speedup is claimed.

## Files

- `PLAN.md`: bounded comparison and scope.
- `host-inventory-v1/`: read-only AWS CPU/memory evidence.
- `runtime_t2_v1/`: one full2-thread trial and its exact custody helper.
- `comparison-t2-v1/`: created only after that run returns and passes.
- `compact_driver_t2.py`, `compact_audit.py`: reduced development path.
- `prepare_compact_transport.py`: refuses preparation until full t2 comparison
  and result acknowledgment pass; creates a fresh isolated compact namespace.
- `compare_compact.py`: validates compact capture/ROI/wire correspondence and
  checks retained state against the qualified full2-thread run.

Existing attempt directories are never reused or overwritten. A failure is
preserved, not retried automatically. The VM guard holds unreceived results;
only its exact receipt may be acknowledged. No VM resize or shutdown is part
of this tuning request.

## Alternative host, not configured

Read-only Windows inspection found an Intel i5-13450HX with10 cores/16 logical
processors, about23.7GiB RAM and4.3GiB free at inspection. WSL is not installed.
More available cores do not establish a simulator speedup. Installing Linux/WSL,
possible reboot, and allocating memory need a separate user decision. No local
SDK installation or operating-system configuration was changed.

## Current continuation

The two-thread trial was manually aborted after the user's explicit force-stop
approval. Runtime3264.580s, exit-9; all1543 returned files were verified and its
failed outcome acknowledged. It is not a completed performance measurement.

The one-thread full-capture trial is running in runtime_t1_v1/runtime-v1,
original local session51104, registered21:18:48 TSI. Actual simconfig confirms
numThreads1. Its1800s runtime limit is prospective; reaching that limit is a
failed throughput screen, not an accepted numerical run.

The compact one-thread driver and future transport factory are prepared.
Nine driver tests and five preparation tests passed. The factory requires a
passing full thread1 comparison and the exact acknowledged receipt. It has
not prepared or launched a remote compact operation. The original compact2
factory remains blocked by the aborted full2 trial; it is not bypassed.

No completed host-time speedup has been demonstrated at this entry.

## Completed compact5 comparison (supersedes the preceding live status)

One completed comparison measured60.74minutes for full5 versus39.40minutes
for compact5:35.14% less host runtime,21.35minutes saved. Same compiled program,
input and five simulator threads. All retained state/vector/scalar arrays match
the separately full-qualified baseline bitwise; root computation765425cycles
is unchanged. The gain reduces development readback overhead. It does not
establish a full-solver, scientific or device-speedup result, and has one sample.

[Exact comparison](comparison-compact5-v1/result.json) and
[receipt acknowledgement](runtime_compact_t5_v1/acknowledgement-v1/result.json)
are complete. Both captures and all earlier failed trials are preserved.
The VM is released to the SCA task and left running; this follow-up is paused.
