# Retrospective complete-control cost diagnosis

This is a local, read-only analysis of all 2,100 already accepted records in
`lattice_endpoint_controls_20261001_v1`, not new solver science or a new success
criterion. The original five-repeat balanced study and its failed superiority
conditions remain unchanged. The source is the verified complete Release
`research-lattice-qualified-controls-2026-10-01`; the raw record hashes must
match its manifest and the study's terminal receipts.

Question: does FSAI's reduced iterative work survive all paid costs, and can the
existing timing records distinguish method differences from sequence-position
variation? Population: five complete cases, five methods, five repetitions;
84 frames per method/repetition. Units: instrumented host seconds, not device
cycles, simulator latency, production throughput or physical samples.

Compute from the raw records, not only the summary:

1. Reconcile all twelve disjoint components against every method total using
   decimal arithmetic; reconstruct all 25 case/method five-repeat totals.
2. For each case, retain all four alternative comparisons. Separately identify
   the fastest-median alternative to FSAI as a retrospective descriptive choice.
   In each actual paired repeat define S = baseline solve minus FSAI solve,
   O = FSAI non-solve minus baseline non-solve. Check FSAI total minus baseline
   total = O - S. No component is removed from measured performance.
3. Group differences into input/order/Jacobi setup, factor/inverse setup,
   operator setup, history, and solve. These are mutually exclusive. A ratio
   O/S is reported only for positive S; it describes accounting, not causality.
4. Reconstruct actual method positions from the saved intents. For each
   case/method compare its one first-position observation with the median of
   its four later-position observations. Preserve all results, including
   reversals. Compare both total cost and the common input/order/Jacobi-setup
   work, which uses the same represented input and source operations.
5. Reconcile raw-trace identities and logical work counts across repetitions.
   Record position/repetition confounding, lack of per-arm CPU/frequency/load
   telemetry, and evidence serialization between measurements. No first-position
   advantage alone establishes cache, scheduler, thermal or allocator causality.

An independent checker will reconstruct the calculation from raw records
without importing the analysis implementation. All 2,100 records are included;
no failures, outliers or unfavorable repetitions are dropped. An executable
notebook companion may display the same calculation, but is not an independent
experiment or a second statistical sample.

Bounds: one local analysis and one local check, each supervised for at most
120 seconds; no solver call, reference load, remote action or numerical change.
The user-authorized window ends 2026-10-01 09:00 UTC. Any follow-up timing
experiment requires its own prospective design and qualification before launch.
