# Lifecycle intervention: correctness preserved, retention removed, no clear timing gain

## Decision

The matched intervention removes the observed callback-cycle retention without
changing numerical outputs. It does not establish a solver speedup, resolve the
large position-associated timing variation, or establish publication readiness.
Use explicit callback-edge release in future harnesses; preserve all earlier
negative performance findings. The next scientific gate is a separate,
prospectively qualified comparison of the neutrality repair against simple
common controls, not another long native solve.

## Completed scope and correctness

All 40 prespecified fresh-process shards completed: water3000 (20 frames) and
AuO960 (16 frames), five unchanged methods, ten balanced orders, two lifecycle
policies. All 3,600 endpoints passed independent represented-equation acceptance.
The independent audit checked 7,600 saved checkpoint scalar calculations; the
two parent comparisons checked 38,880 raw trace arrays exactly (19,440 per
policy), plus 7,200 factor-array comparisons including reused factors.
These are comparisons, not counts of independent chemistry samples.

The independent ledger checker passed all 3,600 endpoint ledgers and 40 shards.
The separate publication analysis checker independently reconstructed 60 paired
and position comparisons from the saved integers. Source/input freeze:
`0a1e5a19229b8472a52e8021ef7f26e66ebfe07c48d6348d407b78c11c1ac145`.
Science-driver wall time was 1,032.2154235999915 seconds; this is campaign
orchestration time, not a solver timing claim. No actual-case shard was retried.

All gates, method arithmetic, chronological accepted histories and factor
policies remained unchanged. Library recurrences were not independently
replayed, and not every saved checkpoint H product was recomputed. Exact parent
traces establish preservation relative to that qualified parent, not an
independent proof of every library operation.

## Lifetime and observed memory

At return, legacy retained the tracked objects in 1,800/1,800 endpoints;
release retained none in 0/1,800. After paid terminal collection, neither policy
retained any of the tracked controller, H64 or FP32-operator objects. This is
transient callback-cycle retention, not proof of an indefinite memory leak.

| Case | Legacy sampled RSS range, bytes | Release sampled RSS range, bytes |
|---|---:|---:|
| water | 344,088,576–414,855,168 | 177,172,480–185,053,184 |
| AuO | 91,635,712–135,639,040 | 67,829,760–79,110,144 |

These are ranges of the ten shard sampled maxima, not exact peak memory or a
memory bound for other cases. Observed GC callback wall duration summed across
the ten shards was 4.1487475 vs 0.1841515 seconds (water), and 0.8749893 vs
0.1280908 seconds (AuO), legacy vs release. Nested GC is already included in
its enclosing timed bracket and is not added again.

## Matched costs: descriptive, not a superiority test

Saving is `(legacy - release) / legacy`; positive means release took less time.
Every row summarizes all ten prespecified matched pairs, with no deletion.

| Case / measure | Median saving | Pair range | Positive pairs |
|---|---:|---:|---:|
| water, registered method aggregate plus cleanup | −0.0994% | −0.5687% to +1.7797% | 4/10 |
| water, whole-shard wall | −0.1063% | −0.6034% to +2.2863% | 4/10 |
| water, whole-shard CPU | −0.0918% | −0.8506% to +1.8525% | 4/10 |
| water, process supervisor wall | −0.1347% | −0.6330% to +2.2636% | 4/10 |
| AuO, registered method aggregate plus cleanup | +0.6234% | −1.7911% to +3.9383% | 6/10 |
| AuO, whole-shard wall | +0.6302% | −2.1378% to +3.9532% | 6/10 |
| AuO, whole-shard CPU | +1.5513% | −1.4409% to +4.1899% | 7/10 |
| AuO, process supervisor wall | +0.5395% | −2.1227% to +3.1934% | 6/10 |

`COST_SCOPE_ADDENDUM.json` was recorded during execution, before paired cost
analysis. The frozen registered primary is retained, but automatic GC may occur
in excluded evidence/orchestration. It therefore does not unconditionally give
equal cleanup scope. Measured GC excluded from that aggregate was 455,137,100
vs 4,700,800 ns for water and 71,313,500 vs 3,903,200 ns for AuO.

The separately prespecified whole-shard bracket includes evidence,
orchestration and terminal cleanup. It excludes interpreter startup/teardown
and final telemetry/terminal serialization, which the supervisor includes.
This supporting measure is not substituted into a new post-hoc superiority
test. Integer nanoseconds are storage units: observed CPU increments were
15.625 ms, so small CPU components can be zero or quantized.

## Position association persists

For each method there are two first-position and eight later-position samples.
First-position method medians were 16.10%–27.01% lower under legacy and
14.80%–26.78% lower under release on water. On AuO they were 30.13%–32.70% lower
under legacy and 28.96%–32.27% lower under release. Explicit edge release did
not remove this association. Its remaining cause is not established here.
Per-method cleanup attribution is unequal under legacy; the balanced fixed
schedule is not randomized and retains order, repetition, cache and thermal
limitations. No causal explanation of historical timing is asserted.

## Failure history and evidence access

Preparation v1 completed its 30 synthetic endpoints but failed to write its
final receipt because two output names differed only by capitalization on
Windows. Both attempts are preserved. Separately named v2 passed 30 synthetic
endpoints, 324 exact array comparisons, 15 engine tests and five instrumentation
tests. This was not a real-case retry or a change to numerical requirements.

`SUMMARY.json`, `LEDGER_CHECK.json`, per-policy `PARENT_COMPARISON.json`, raw
terminal/telemetry/trace files, and the independent publication
`ANALYSIS_CHECK.json` support this report. All intervention files, both
preparation attempts, frozen inputs/references and the 180 matching parent
endpoints are retained losslessly in the content-addressed Release archive.
Repeated bytes are stored once, with every original path and hash preserved.
The preceding full 420-endpoint parent Release remains the wider historical
dependency. Restore safety was tested on a small fixture; the entire archive
is blob/hash/census checked, not claimed fully restored and rerun.

## Publication boundary and next gate

The earlier five-case registered FSAI superiority gate remains unpassed. The
accurate SDK-derived native two-H control remains faster than the custom dense
and sparse controls; this host harness intervention changes none of that.
The replicated CHO105 5.8279% cycle saving remains case-specific. The accepted
3,000-row native cold solve is preserved, not repeated.

`NEXT_GATE.md` proposes testing the qualified prefix neutrality repair against
accurate mean removal and fixed first/last/largest-magnitude coordinate
compensation on all 420 saved parent endpoints. It is not frozen or executed
by this report. Simple controls may eliminate the apparent repair advantage;
their failure alone would not prove novelty. Prior summation and conservation
projection work further rule out a broad claim that either primitive is new.
See `RELATED_WORK_SCREEN.md` for the bounded primary-source screen and limits.
An independently useful, publication-level contribution is still an open goal.
