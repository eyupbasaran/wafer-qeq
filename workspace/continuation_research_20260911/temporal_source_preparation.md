# Consecutive-frame preparation: source recovery

11 September 2026. Read-only planning findings; no source replay, exporter build or VM connection has begun.

## Minimal next source operation

Generate a genuine continuous R1 trajectory from original seed 4928459 through timestep 1016. Retain history frames 997--1000 and evaluation frames 1001--1016. Keep the same QEq and NVT fix instances from timestep zero. The current full-solver Kahan result supplies a stronger standard control; it does not yet select the sequence solver or establish temporal benefit.

Reusable local sources:

- `../continuation_research_20260910/heldout_r1_1000_v1/remote_pilot.py` and `launch_pilot.py`: prior input derivation and bounded source execution.
- `../continuation_research_20260910/heldout_r1_1000_v1/review/source_state.py` and `audit_source.py`: preserved checkpoint comparison.
- `../waferqeq-lammps-export/src/REAXFF/fix_qeq_reaxff_export.cpp`: existing exporter overlay.
- `../continuation_research_20260910/r1_1000_qeq_v1/`: sparse reconstruction and source validation.

Inherited source parameters: 300 K, NVT damping 50 fs, timestep 0.5 fs, source QEq tolerance 1e-6 and maximum 400 iterations. Verify all exact source/input/binary identities from the existing receipts before a new launch. Do not assume the latest source checkout equals the pinned exporter binary.

## Required narrow changes

1. Add an output-only timestep gate for 997--1016 before export edge enumeration and file writing. The exporter must still execute the same QEq solve and maintain its genuine history on earlier steps.
2. Capture the actual predictor history before prediction and after update, aligned with each operator and charge vector.
3. Adapt sparse validation for explicit nonzero timesteps and nonzero history. The earlier trajectory validator assumes a zero-history first frame and cannot be used unchanged.
4. Define explicit byte and wall/CPU bounds for this capture before launch. Preserve existing evidence and use a fresh namespace.
5. Compare a matched stock replay and instrumented replay at retained observable checkpoints, including existing steps 0 and 1000. A match verifies those observations, not every unobserved prefix state.

The previous dump includes positions, charges and velocities, but lacks the thermostat state and auxiliary QEq history. Starting from that dump is not an exact continuation. Installing the exporter fix at step 997 resets history. Splitting a continuous run into two run commands can introduce another setup QEq invocation; prefer one continuous run unless the pinned source proves equivalence.

## Output and time planning

The existing exporter writes approximately 56,327,922 bytes per full operator. Unchanged execution through timestep 1016 would produce roughly 57 GB. Twenty retained operators are approximately 1.13 GB uncompressed. Existing 64/128 MiB overall and 16 MiB stock-file caps must be deliberately replaced by bounded capture limits, not disabled.

The prior stock 1000-step run took approximately 201 seconds. A linear estimate for 1016 steps is 204 seconds. Matched stock plus exporter source execution and writing may take about 7--10 minutes, before build, transfer and validation; this is a planning estimate, not a measured new runtime. The exact pinned Linux binaries are on the VM, so new genuine frames require VM access. Local code preparation does not.

No new consecutive window exists yet. Preserve the five pending cases in the separate six-snapshot cold-start study. After source qualification, first test competent ordinary warm starts before committing to anchored-increment implementation. See the previous `native192_compensated_v1/NEXT_DECISION.md` for history fairness and complete-work requirements.
