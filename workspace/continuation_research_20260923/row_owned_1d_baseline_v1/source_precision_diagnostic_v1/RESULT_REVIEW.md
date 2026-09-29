# Source-coefficient precision: verified frame 998 diagnostic

The original pre-rounding matrix and electronegativities give the same pass/fail classifications as the represented FP32 problem for all nine saved endpoints. Both pairwise and Neumaier checkpoint methods pass in all three tested coordinate orderings. Ordinary summation fails in all three. Existing represented-problem acceptance records remain unchanged.

This was a post-hoc diagnostic with all nine endpoints fixed before the new reference calculation. It ran locally and did not repeat any iterative solver trajectory or execute a Cerebras simulator. Two sparse factorizations produced auxiliary-system and KKT references. These are different formulations using the same SuperLU backend. Their charge vectors agree within 5.11e-15; the source KKT relative equation residual is 2.31e-15. A separate saved-output verifier checked the equations, original-coordinate mappings, all endpoints, signed error decomposition, and 87 input identities.

## Charge errors

Values below are maximum absolute charge errors in units of 1e-6 elementary charge. The fixed engineering acceptance allowance is 1.0 in these units. Joint acceptance also requires projected relative residual at most 1e-6 and scaled neutrality at most 2^-24.

| Ordering | Checkpoint method | Against represented H32 reference | Against source H64 reference | Joint result under both models |
| --- | --- | ---: | ---: | --- |
| Seed 0, retained | Ordinary | 3.669 | 3.893 | Fail; iteration cap |
| Seed 0, retained | Pairwise | 0.669 | 0.640 | Pass |
| Seed 0, retained | Neumaier | 0.671 | 0.608 | Pass |
| Identity, new | Ordinary | 1.122 | 1.279 | Fail; online return |
| Identity, new | Pairwise | 0.740 | 0.683 | Pass |
| Identity, new | Neumaier | 0.850 | 0.783 | Pass |
| Seed 1, new | Ordinary | 4.466 | 4.538 | Fail; iteration cap |
| Seed 1, new | Pairwise | 0.791 | 0.930 | Pass |
| Seed 1, new | Neumaier | 0.791 | 0.742 | Pass |

The two reference charge vectors differ by up to 3.0708521059352734e-7, or 30.71% of the fixed charge-error allowance. Input rounding is therefore relevant to this allowance even though it does not change these nine classifications. The seed-1 pairwise endpoint has only about 7.02% of the charge allowance remaining under the source reference. This single observation is not a robustness guarantee for other inputs.

The signed decomposition is retained componentwise:

`q - q_source = (q - q_represented) + (q_represented - q_source)`.

Its stored/recomputed closure is exactly zero in this calculation. Maximum norms of the two components must not be added as if they were signed errors: representation and iterative error can partially cancel. Five of the six accepted endpoints have smaller maximum error against the source reference; one has larger error.

## Consequences for the research plan

1. Preserve both stable checkpoint methods for a measured native comparison. Neumaier's lower work counts in some orderings do not establish a universal advantage; identity ordering ties pairwise.
2. Maintain separate represented-system and source-system error reporting. Do not describe an FP64 solve of promoted H32 as a pre-rounding source reference.
3. Keep the charge gate as a numerical acceptance criterion. Its physical effect on forces, energy or trajectories has not been established. More accurate residual evaluation alone cannot guarantee this separate forward-error requirement.
4. Prioritize a completed native full solve and an accepted-solution comparison against a feasible conventional baseline. More permutations or nearby-frame host sweeps do not close that measurement gap.

No new end-to-end performance or publication-readiness claim follows. The prior single-operator 24.09% cycle reduction is separate evidence and cannot be combined with these host results into a predicted QEq speedup.

## Exact evidence

- Frozen plan: `b8f2062919a7d22c482b275ba12839cd5d41c1385e7f84d1096c5aac1ddb8e1c`.
- Diagnostic result: `57374d82cbebe82eea74a759fd9adb4afc0fb9d267faa375a2ada8cbabf8e4e0` (`output-v1/result.json`).
- Independent saved-output audit: `4af3be7c13856ea6cd086bba42d84b2a635159b87853c1fc23c7b94bf3021e85` (`../source_precision_saved_audit_v1/result-v1.json`).
- Source reference vectors: `3fd527b3eef4019e0d25d04d364f6bcc419cfe8dd177b70df23c1171ebae71c3`.
- Signed endpoint errors: `2dcb5c9eeab4a1fbf82c8534ee592b4c84c7a7d96677ed156e312c7deb6a4a92`.

Seven source/preflight tests and seven independent-verifier tests passed. The single reference operation finished in 4.394 seconds and the saved-output verification in 1.387 seconds under separate watchdogs. These durations describe local diagnostic execution, not scientific performance.
