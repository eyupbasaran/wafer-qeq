# Independent audit: four saved controls

**All four captured trajectories passed the independent audit.** The audit ran once after complete capture, following8 passing synthetic controls. It recomputed219 recorded updates and223 checkpoints; it did not rerun an iterative source solve or call METIS.

The conventional strength-greedy three-row control has fewer iterations and lower aggregate halo, packet and Manhattan word-hop counts than the saved identity and atom-Morton controls on this frame. The earlier apparent conflict between convergence and aggregate communication among those saved controls should therefore be withdrawn as motivation for a new method. The complete graph-partitioner comparison remains missing; this result does not establish novelty or an optimum.

| Saved control | First primary joint gate | First sensitivity joint gate | Unique halo entries | Peer packets | Scalar unicast word-hops |
|---|---:|---:|---:|---:|---:|
| Jacobi, identity ownership |44|58|548,660|236,136|10,400,549|
| Identity blocks,3rows |40|50|548,660|236,136|10,400,549|
| Atom-Morton blocks,3rows |48|65|560,925|244,456|10,465,373|
| Strength-greedy blocks,3rows |38|46|477,869|181,796|8,854,317|

The primary gate requires true projected stationarity eta≤1e-6, maximum charge error≤1e-6e against the same-H64 KKT reference, and absolute neutrality≤1e-10e. The sensitivity gate tightens the first two thresholds to1e-8. Each table entry is the first joint crossing in the same continuous trajectory, not a recursive-residual stopping point. All final true eta values lie between2.73e-9 and8.65e-9; final maximum charge errors lie between6.10e-9e and9.50e-9e; final neutrality is at most1.35e-14e.

Each completed update used one Krylov H product and one separately counted certification H product. Final totals are116,100,130 and92 H products respectively. Initial/reference preparation is separately identified. The audit checked every intermediate q/r/p update, source-H product, projection, constrained action, curvature, alpha/beta/rho value, certificate and first-milestone cost snapshot. Source-derived3x3 inverse actions were used solely as independent witnesses for the recorded Cholesky actions; the full source H was never factored or inverted by this audit.

All four ownership placements were independently rebuilt from original saved memberships and source coordinates using the common periodic-centroid Morton rule. Every per-owner matrix/halo/peer/partial-byte count, per-phase send/receive count, maximum and owner-at-maximum list was checked across4,000owner records. Halo and packet conservation passed. Native graph-group output was not inserted into any solve.

The preceding incomplete METIS record remains in both preparation and batch: two cardinality-ineligible CUT outputs, one clean VOL timeout, and three unrun cases. `standard_partition_comparison_complete` remains false. The new saved-control child time9.639868300s was deducted from the already-spent126.380249302s partition ledger, leaving763.979882398s of its original900s total. These are host orchestration durations, not device timings or solver speedups.

Limits: one initial source frame, FP64 CPU numerical execution and exact-three ownership; a numerical reference-charge oracle, not physical/chemical validation or a deployable stopping rule; conventional preconditioners; structural communication proxies, not network latency or full resident memory fit. The two-iteration primary improvement over identity is modest and should be stated as such.

## Custody

- Preparation SHA-256: `6e4e50db01c1fb771634d9059b1488b369ea2efe64a575c5b5cdc925a9a90452`.
- Batch SHA-256: `8c72c6b9555158b17f53b1b41ba28430a53669654f9be2110c5de40f9e410344`.
- Auditor SHA-256: `49c4e927bb81df24e0ead785dbe44c5e8e3ccea572f43e9ab2c1adea313819ba`.
- Audit result SHA-256: `8b76b91b9e2fc141b2bbb77c8a5d0e49d04fe25bc3ca1ef4ffd210d611aba0ef`.

Exact artifact hashes were authenticated separately from numerical agreement. FP64 cross-checks allow3e-12·max(1,|a|,|b|) absolute differences for independently evaluated scalar/block arithmetic; q/r/p update links and ownership/count arrays are checked exactly. Joint-gate decisions are recomputed from the actual saved charges and original source, rather than accepted from reported residuals. Existing source/capture/preparation files were read-only throughout.
