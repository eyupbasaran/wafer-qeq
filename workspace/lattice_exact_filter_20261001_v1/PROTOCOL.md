# Exponent-span exact FP64 filter, version 1

Frozen before evaluating this candidate on the complete corpora. Deadline 2026-10-01 09:00 UTC /12:00 Istanbul. No remote science or source retry. This tests a lower-overhead certificate, not a new summation theorem, solver run or native speedup.

## Unchanged decision

Domain: contiguous native one-dimensional FP32 array, length 1..3000, finite only. Refuse invalid/nonfinite; all zeros accept. Exact predicate remains abs(sum(q))*2^24 <= sum(abs(q)), with no projection, tolerance change or approximate reference.

Decode only the nonzero FP32 biased exponent fields, minimum m and maximum M. Set k=max(m-1,0), c=ceil(log2(n)), B=23+M-k+c. If B<=53, every possible partial sum of the represented signed inputs and their absolute values is exactly representable in FP64. Compute two FP64 NumPy sums and exact power-of-two threshold scaling; return the exact comparison with a compact guard-and-totals certificate. Otherwise use the original outward interval tree and exact-integer fallback unchanged, preserving its complete trace.

The proof and independent checker are in CORRECTNESS.md and checker.py. No favorable input-dependent change after freeze. Missing/failed outcomes remain visible; no retry or selection.

## Complete populations

All 420 exposed real vectors and all 640 exposed synthetic vectors from the prior filter qualification. New fixed seed 202610010742 generates another 640 vectors using all five original families/16 lengths/eight variants; an additional128 exponent-span transition vectors use the same lengths and offsets -2,-1,0,1,2,3,5,9 around the 53-bit bound. There are 1828 total inputs: 420 real,640 exposed synthetic,768 prospective synthetic. The prospective population is synthetic, not chemical generalization. Real duplicates and missing exact-negative real examples must be reported.

Qualification uses the old18 named fixtures,3 extreme-domain vectors,5 width-transition probes,7 invalid inputs and5 deliberately corrupt certificates. Source hashes are frozen before new corpus generation and policy outcomes. Four fixed modulo-index shards cover all inputs. Each worker preserves unchanged q, decision, complete emitted trace, timings and terminal receipt. All science completes before audit. The checker independently computes the bound via frexp and every exact sum via Fraction, verifies exact FP64 totals on fast paths and calls the original complete independent interval checker for fallback trees.

## Component cost, not application speed

Only after complete independent correctness audit, run five paired repetitions on all16 population/case-or-family groups, alternating method order by group/repeat. Both old interval and new lattice candidates receive the same loaded arrays. Time complete function calls through decision and emitted certificate construction, including scans, conversion, arithmetic and allocations; exclude input loading, post-call verification, serialization and destruction of returned trace. Those exclusions are identical boundaries, but different certificate sizes affect end-to-end costs not captured here. Retain all80 pairs, branch counts, integer wall/CPU times and all no-benefit cases. No extra warmup, best-run selection, solver-latency extrapolation or native claim. Each measured return must match its independently checked decision and leave q unchanged.

## Hard bounds

Preparation/qualification600s; four science children x180=720s; four audit children x180=720s; benchmark180s; reconciliation180s; publication600s; closure600s: total3600s. Science admission requires3000s remaining; audit2280s; benchmark1560s. Internal worker/audit/benchmark budgets150s; one attempt per child. Keep8GiB free-disk and128MiB worker evidence limits, single-thread bounded supervisors. On failure, preserve evidence and do not treat process timeout as numerical rejection. No deletion, resource resize, physical WSE or deadline extension.
