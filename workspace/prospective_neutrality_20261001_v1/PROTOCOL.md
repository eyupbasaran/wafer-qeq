# Prospective neutrality gate sequence study

This study tests whether the certified neutrality decision avoids unnecessary corrections on new prescribed molecular trajectories when each solver uses its own accepted-charge history. It does not establish a general speedup, native wafer performance, or a publication-ready contribution.

## Scope fixed before source generation

Use all 16 frames from each AuO960, FeOH3-105 and ZnOH2-105 source sequence generated with velocity seed 20261002. The previous seed was 20261001. Keep the original forcefields, 500 K velocity setting, 100-step burn-in, 0.25 timestep, explicit QEq parameters and tight source gates. Source generation consists of stock, exporter A and exporter B for each case; all dumps and repeated exports must match exactly. Preserve all failures; no case, frame or seed replacement after outcomes. These are new-seed trajectories within exposed chemistry families, not independent chemical validation.

## Frozen comparison

Compare legacy rounded-neutrality acceptance against the already qualified directed-interval predicate with exact fallback. Use projected Jacobi CG, constrained Jacobi CG, constrained first-frame FSAI CG, MINRES KKT and direct Cholesky. Keep the original residual gate, 200-update and 400-H caps, factor degree 32, first-frame factor reuse and library tolerances. Both policies still compute and pay historical neutrality scalars. The new policy changes only neutrality adjudication after the residual passes. Every used certificate tree is retained and independently replayed.

Each policy and method starts with empty history, then predicts from its own last four accepted charges. No historical shared starting vectors are injected. Consequently later recurrence differences are workflow effects, not isolated predicate overhead. Keep method ordering rotated by case and policy ordering alternated by case. One complete paired run is a diagnostic; do not infer a speedup from unreplicated wall time.

## Evidence and validation

Separate lossless H32 and chi32 solver containers from represented-equation references. Candidate runs do not open references. After all six shards terminate, independently verify every final charge, residual, scalar gate, certificate tree, history transition, correction proposal and cost ledger. Recheck exact final neutrality with Fraction for both policies. Preserve failures as findings without changing historical gates. Audit does not claim replay of every H product or library recurrence.

## Deadline and bounds

End all work within 2026-10-01 09:00 UTC. Initial full reservation is 7800 seconds: three source launch/retrieval/ACK/validation bundles 3450; preparation and synthetic qualification 600; six solver shards 1080; six audit shards 1080; publication 600; closure 600; slack 390. Each local shard has a 180-second external supervisor and 150-second internal guard. Remote source bounds and process identities are unchanged. Admission is rechecked before each stage. No retry after uncertain launch, conflicting remote science, resource purchase, physical WSE execution, or modification of old evidence.
