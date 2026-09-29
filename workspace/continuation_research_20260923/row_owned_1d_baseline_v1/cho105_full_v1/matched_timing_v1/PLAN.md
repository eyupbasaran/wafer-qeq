# One matched CHO105 native-simulator timing comparison

Read saved evidence only after both ABI5 and ABI6 have complete retrieval,
exact receipt acknowledgements and independently accepted final endpoints.
Require explicit SHA-256 arguments for the two canonical final audit results.
This add-on does not modify their `timing_benchmark_qualified=false` flags.

The primary interval is the root PE's `pilot_time[3:6]-pilot_time[0:3]`.
Both sources start this clock after cold local vector/state initialization and
input checks, immediately before the phase100 startup collective. They stop
it inside the final consensus callback, before QFP event9 and command-stream
unblock. It includes startup collectives, H applications, scalar/vector work,
guards, checks, restarts and final consensus. It excludes earlier local
initialization, SDK load, host transfers and the final print/unblock tail.
Use **startup-collective-inclusive resident interval**, not end-to-end time.

All35 PE clock arrays are read, but only root(6,4) records nonzero clocks.
Non-root words must be zero. These are root-local elapsed cycles, not the
maximum of35 independently timed solve intervals. Require no observed48-bit
wrap and positive intervals, consistent with the existing terminal auditor.
Decode each widened MEMCPY16 wire word by its low16 bits and bind decoded
values to both the per-record NPZ and merged capture.

`time_words` is reset on every H application. Only the final Hq READY-root-
prebroadcast to DONE-root-prebroadcast interval survives. It excludes that
H's prior matrix scan/PRECHECK/READY reduction and subsequent DONE broadcast/
callback work. It is not total H time or a matched fixed-vector H benchmark:
the final q may differ between the two solvers.

Complete QFP logs can additionally describe all H launch-to-callback spans.
Their boundaries include broader H protocol work and printing effects. Match
H/update/checkpoint counts and terminal reason to the all-PE raw status.
Partition only the first-to-last QFP span into nonoverlapping H spans and
the remainder. Keep this simulator-log clock accounting separate from the
raw TSC interval; do not assert cross-clock absolute alignment or add per-PE
maxima. Logs unavailable/incomplete invalidate that optional decomposition,
not the raw accepted-solve interval.

Both sources use the same H implementation, guards, timing functions, root,
input/matrix, gather and scalar collective. Their recurrence differs. QFP
event schema is shared, but event counts and update-boundary work may differ
with trajectories. Instrumentation is included and its overhead is unmeasured;
no subtraction or claimed uninstrumented speedup is justified.

One pair supports a descriptive ratio of accepted resident cycle counts for
this105-atom frame, mapping and software versions. It establishes neither
statistical repeatability nor hardware throughput, universal convergence,
chemical generality, or a novel algorithm. Keep caps, failures and inaccurate
endpoints visible and refuse an accepted-solve timing ratio for them.
