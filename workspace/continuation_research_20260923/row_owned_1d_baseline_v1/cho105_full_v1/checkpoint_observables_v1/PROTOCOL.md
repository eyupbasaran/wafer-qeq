# All saved centered checkpoints: fixed-charge observables and paid work

This is a saved-only posthoc diagnostic on the same four CHO development frames (0, 1, 7, 15). It creates no solver trajectory, factorization, tolerance sweep, or native run. Existing stopping decisions and qualification gates remain unchanged.

## Fixed denominator and limitation

Include all eight saved `check` events: `check-00` (event 3, original online failure) and `check-01` (event 9, original online acceptance) from each trajectory. The archived FP32 `q` is the charge vector actually checked. Read its bits unchanged; do not reconstruct from s/t or project again. There are no charge-check observations between these two points. This cannot locate the cheapest adequate iteration or prove a different stopping policy converges.

The frozen parent evidence contract closes the full original host trajectories, independent H/recurrence audits, reference provenance, source data, and complete event identities. All original failures stay visible. No case is selected by its observable result.

## Work accounting

Use each check's `counts_after`, including the check itself, all initial work and paid centering. H products are `source_returned_matvecs + fresh_residual_H_products + H32_checkpoint`. SUM values are auxiliary logical reductions + charge global reductions + reconstruction reductions + centering SUM. Join every product ID to the canonical paired schedule prefix; reject duplicated, omitted, future, or checkpoint-straddling lanes. End the SUM prefix at that check's `charge_L1` and require the complete eight-stage check tail. Its width sum must equal the paid logical SUM count.

The paired traversal and SUM-phase counts describe a legal mathematical schedule from saved events. They exclude native guard phases and predict no time or cycles. Sequential H values and paired traversals are separate quantities.

## Observables

Reuse the previously audited exported-QEq source model, all half-edge multiplicities and original H64 references. Report fixed-charge force RMSE, component maximum and atom-vector maximum in eV/angstrom; charge/reference errors; signed raw energy difference, quadratic error, neutrality and reference-roundoff terms in eV. Retain the represented-H32 reference evaluated under H64 as the quantization control for every frame. Recheck independent Horner/explicit-edge/`fsum` formulas for all eight observations and four controls.

The force is the negative coordinate partial derivative of the exported QEq objective at fixed q and cell. It excludes the rest of ReaxFF and charge-response derivatives. It gives no MD-stability or physical-acceptability result. Raw nonneutral energy gaps are gauge sensitive: shifting all chi by c changes the gap by c*sum(q-qref). Show the raw value and neutrality term alongside the quadratic term; never modify q to improve this diagnostic.

Four predeclared plotting guides for force-component RMSE are 1e-8, 1e-7, 1e-6 and 1e-5 eV/angstrom. They are descriptive scale markers, not accepted chemical/MD tolerances. Do not promote failed online checks based on them.

## Execution

Source tests and prospective selection do not evaluate checkpoint forces. After parent review, freeze `plan.json` exclusively, then invoke `run.py --plan-sha256 SHA` exactly once with the existing local watchdog (120 s outer, 110 s cooperative). Preserve any failure; no retry. No production evaluation is authorized by source preparation alone.
