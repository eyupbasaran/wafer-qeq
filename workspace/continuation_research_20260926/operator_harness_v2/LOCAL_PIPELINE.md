# Local post-run validation

The remote harness remains frozen by `FREEZE.json`. `pipeline.py` is local-only and does not enter a remote package.

`joined_audit(capture, fixture, arm, admission_path, admission_sha)` verifies:

1. The exact caller-pinned actual compile admission, and the runtime's byte-equivalent recorded admission object.
2. The authenticated source manifest, fixed full-3000 geometry, two operator entries, unchanged complete dynamic ABI, and source/fixture identity.
3. Every raw transfer identity and widened wire-to-array decoding, the closed read plan, and the one-session/two-upload/one-entry lifecycle.
4. All 6,000 numerical output words, 40,000 status words, input echoes, collective words, and prospective static prefixes.
5. Every local timestamp and the root common bracket, then independent agreement with the pinned clock helper.

`pair(...)` additionally requires the same arithmetic variant for dense and sparse. An explicit-DSR dense run cannot be silently compared against a natural-CSL sparse run. The common root bracket is reported separately from local phase maxima. Their sum is never substituted for measured paid cost.

Example command:

```text
python -B pipeline.py --fixture ../operator_harness_v1/fixture-v1 --dense-capture DENSE_CAPTURE --dense-admission DENSE_ADMISSION.json --dense-admission-sha256 DENSE_SHA --sparse-capture SPARSE_CAPTURE --sparse-admission SPARSE_ADMISSION.json --sparse-admission-sha256 SPARSE_SHA --output FRESH_LOCAL_PAIR.json
```

The result remains `PASS_LOCAL_MATCHED_TWO_H_V2_PAIR_PENDING_OUTER_CUSTODY`. It does not establish native execution by itself. The external runtime receipt, exact acknowledgement, fatal-error scan, and complete source/ELF/runtime transport binding still have to pass before interpreting performance.

Six synthetic end-to-end tests passed in a 6.42-second bounded capture. They cover paired raw/numerical/clock processing, wrong admission SHA, actual natural-candidate manifest compatibility, mixed arithmetic rejection, raw output corruption, and wrong clock dtype. Synthetic captures never count as native results.

Pipeline SHA-256: `e96d1e2ff3d5b5211cb6478be34859257b39f053a5df6635ee5d345a431360fd`.

Test capture result SHA-256: `624c2b18f148ec7d1a3fe44a1608da2c449f10c113c90a34652634fc4a60bbd2`.

Independent clock helper SHA-256: `0dd6a44b71847399918825c7533ca05be32788e49744151e258e51c620fc735b`.

## Natural-arithmetic preview compatibility

The inspected natural dense manifest is `4a88750646916e07756b5fc5cee586e79716b808fb0f21a849ff20730504abc1`; sparse is `a79d5b76cf7522c59eb7943e49d2c600e97a00a7a06aa4fdf87c8af85d222ba0`.

Both retain the accepted manifest schema, fixed parameters, fixture identity, full initializer records, and exported ABI. Only `kernel.csl` changes in each source inventory. The existing compile-admission assembler can process them after fresh actual compilation, all-owner ELF replay, receipt retrieval, and acknowledgement. Prior explicit-DSR build admission cannot admit these new kernels.

The same fixed 6,000-word oracle remains required; no tolerance changes are allowed. Passing those two inputs would establish agreement for this fixed test, not universal FP32 equivalence or general compiler contraction behavior. The preview's original decision wording about full runtime static readbacks needs the prospective v2 prefix qualification, communicated to its source owner. No other folder was edited during this review.
