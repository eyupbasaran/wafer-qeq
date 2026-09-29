# Reading the checkpoint progress trace

These markers describe the instrumented program. They do not validate numbers,
prove a deadlock, or measure uninstrumented solver performance. Missing later
markers within a finite run can indicate slow execution, failure or stalled
communication. Check the preserved log and process outcome before interpreting
an absent marker.

## Decision guide

| Last observed region | What is established | What remains unresolved |
| --- | --- | --- |
| No `R 1 0` start | No instrumented start was observed. | Entry execution, input delivery and logging format/location. |
| `R 3 2`, without `R 4 2` | Initial Hp launch point was reached. | Input staging, PRECHECK, transpose, native SpMV and wrapper completion are inside this interval. |
| `R 3 5`, without carry markers or `R 5 2` | Hq launch point was reached. | Its front-end, gather and Q_READY release. The serial Kahan loop has not been observed. |
| `R 5 2`, but no `C 1` | The root passed its Q_READY validation and reached the carry launch point. | Other callback delivery, column-zero initialization/guards and first compute entry. |
| Carry entry without matching exit at sampled column x | That row band entered `compute_block` after its initial invariant guard. | The arithmetic loop, runtime/compiler behavior, or eventual completion. |
| Carry markers advance through sampled columns | Those particular row bands made forward progress over the observed interval. | Other bands and future progress; no whole-grid conclusion follows from one row. |
| All 30 rows have column-49 exit, without `R 4 5` | All observed forward carry loops reached their last-column exit. | Output commit, westward return, native completion and DONE collective/release. |
| `R 4 5` followed by phases 22,23,24,25,26,28 | Hq reached its callback; checkpoint scalar work reached the listed callbacks. | Callbacks are logged before their validation. Independent numerical readback is still required. |
| Restart phases 4,5,6,7,30 and `R 3 6` | Execution selected restart and reached the next ordinary Hp launch point. | Next-H execution, completion and validation. |
| `R 6 reason` | The root reached the point immediately before `unblock_cmd_stream`. | Actual command-stream release on every PE, completed D2H, SDK stop and numerical audit. |

Root H values encode `2*epoch + mode`: 2 is first ordinary Hp, 5 is checkpoint
Hq, and 6 is the post-restart ordinary Hp. `R 3` precedes input staging and the
`start_operator` call. Root `R 4` is H-done callback entry
before invariant validation. Root phase markers likewise precede validation.

Terminal reason 5 selects the diagnostic-complete path; reason 1 selects early
checkpoint acceptance, so restart was not exercised. Reasons 2, 3 and 4 are
failure exits (update limit, numerical/protocol failure, and the zero-RHS path
failing acceptance respectively). The full fixed probe should not normally
reach its update limit after a single update. A reason is a reported control
outcome, not independent numerical certification.

## Sampling limitations

Carry markers sample x = 0, 12, 25, 37 and 49 separately for all 30 row bands.
After column-0 exit and before column-12 entry, there are eleven uninstrumented
compute blocks and the connecting transfers. That gap cannot distinguish a slow
block from a specific transport stall. The trace can locate an interval, not an
exact unsampled PE. A sampled entry/exit pair brackets a compute call, not pure
arithmetic: it includes instrumentation and simulator scheduling effects.

Non-root PEs may start carry before the root logs its Q_READY callback. Logs from
different PEs can also be appended out of cycle order; the parser uses simulator
cycle stamps while retaining original source lines. Neither case alone is an
error. Compare per-row progress, not a single global last line.

The one-hour diagnostic is useful even without terminal readback if it reveals
the occupied stage and advancing carry positions. If it never reaches Hq, it
does not test the Hq slowness hypothesis. If it stops within an unsampled interval,
the next diagnostic should target that interval rather than repeat the same
uninstrumented timeout. Any repair must later be validated without diagnostic
instrumentation; static memory fit does not establish dynamic-stack safety.

One hour may be insufficient to reach column 12 when scalar Kahan work per
block is costly. Column-0 entry/exit pairs would still bracket completed compute
calls on the observed bands. Their instrumented durations help locate where time
was spent; they do not establish pure arithmetic cost or that later bands and
the remainder of the communication path are free of stalls.
