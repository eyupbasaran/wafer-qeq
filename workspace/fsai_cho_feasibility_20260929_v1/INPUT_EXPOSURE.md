# CHO105 input provenance and exposure

The entire chronological CHO105 exact-v1 trajectory, frames0..15, is used.
Every frame was already exposed in preserved prior experiments, including
wafer-qeq/experiments/006_cho105_sparse_wse/M2_FULL_RESULT.json. Neither frame7
nor15 is a holdout. This is a transfer/development screen, not independent
generalization evidence and not an isolated test of chemistry versus ordering.

INPUT_PREPARATION.json records original manifest, arrays and all16 raw export
hashes. Only hessian/electronegativity arrays were materialized from arrays.npz;
raw atom parsing reads tag,chi,eta only. Source q/s/t/history was not parsed.
The new closed solver-only bundles contain H32 CSR, chi, exact FP32 reciprocal
B, and original Jacobi w=B. All16 raw H/chi reconstructions exactly matched
archived values before one FP32 cast; per-frame NNZ was checked, not assumed.
Periodic and self-edge contributions are preserved without deduplication.

Initialization is identity in original atom tag order1..105. PREPARATION.json
binds the preserved Sept28 solver-only CHO frame0 fixture and verifies bitwise
H32/chi32/B equality without loading its independent numerical reference.
The new candidate is not given raw archives or reference vectors as arguments.
This is reviewed source/package/process separation, not OS-level access tracing.

The manifest retains local-only-pending-review data redistribution status.
Existing private research archival does not grant public redistribution rights.
No public data release or license change is included in this phase.
