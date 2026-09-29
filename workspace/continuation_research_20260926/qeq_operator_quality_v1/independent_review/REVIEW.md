# Independent review of the secondary QEq product-quality screen

Reviewed `PLAN.md` and `screen.py` at SHA-256
`018eac8e788833e2542c089189d6a0355541725fd1fd2149fea4655844c89217`.
Also read the complete pinned September 23 numerical helper and the SDK fixture
builder. No active sparse or SDK run, terminal native capture, or VM was read.
Tests used frozen input/permutation archives and explicitly synthetic captures.

## Decision

No blocking mapping or scope defect was found. The screen is suitable as a
secondary host-FP64 product-quality diagnostic, provided the separate native
auditor supplies full custody, protocol and actual ACK acceptance before any
native result is reported. This review does not qualify a native measurement.

## Coordinates and checkpoints

`columns` splits each PE's six words into its three q55 entries and three q48
entries. Flattening the PE grid in row-major order produces 3,000 entries per
epoch. Indexing that ordered vector by `old_to_new` correctly recovers original
coordinates for both geometric and seed-0 row ownership.

The tests independently scatter every word using `new_to_old`, explicit y/x/row
loops, and the original preserved permutation archives. All 6,000 geometric
words and all 6,000 SDK words match the coordinate oracle. Seed-order gathering
then recovers the separately pinned q55/q48 checkpoint arrays exactly. The
screen's final gather by the helper's `p` is correct because the unchanged helper
subsequently indexes by its inverse.

The epoch order is explicitly `[55,48]`, while the helper's stored checkpoint
order is `(48,54,55)`. The selected indices and transpose preserve this intended
order. Current frozen SDK canonicalization changed zero signed-zero words, so
the screen's raw-word equality check is consistent with the exact inputs.

## Scope and limitations

- The existing numerical thresholds remain unchanged: 5e-7 online proxy and
  projected-product budget, 1e-6 endpoint residual, and the existing charge and
  neutrality gates.
- The reference residual and product error use host-FP64 arithmetic on the
  represented H32 matrix and supplied FP32 charge checkpoints. “True residual”
  here names that independent FP64 recomputation, not exact rational arithmetic.
- No native projected reduction, norm, stopping decision, new charge iterate or
  complete solve is reconstructed. The original helper's false qualification
  flags survive the screen's report update.
- Receipt hashes bind the four selected terminal files, and the aggregate
  capture is joined to the session record. The script does not replay complete
  transport, all raw files, source/ELF evidence, fatal-process diagnostics,
  operation semantics or actual ACK. In particular, `operation.json` is hashed
  but not semantically audited. This is consistent with the documented external
  native-audit requirement; it must not be presented as self-contained custody.
- Finite captured values alone do not replace the primary exact operator gate.
  The separate primary audits remain authoritative for their stated acceptance
  contracts.
- The diagnostic was chosen after the dense result was available. The plan
  correctly identifies it as secondary, and no threshold was changed here.

## Independent tests

Eight tests passed in 0.429 seconds; bounded capture wall time was 0.673 seconds
with one local Python process and a 120-second maximum.

Coverage includes all-word geometric/SDK scatter, independently preserved
checkpoint equality, helper round-trip mapping, epoch/inverse-coordinate
mutations, invalid shape/dtype/non-bijection rejection, actual `run` entrypoint
tests for all three arm names using synthetic captures, input swaps, nonfinite
products, altered aggregate hashes/files, and unchanged thresholds/scope flags.

Evidence is retained in `capture-v1`. No source under review was modified, and
no actual product-quality result was computed by this reviewer.
