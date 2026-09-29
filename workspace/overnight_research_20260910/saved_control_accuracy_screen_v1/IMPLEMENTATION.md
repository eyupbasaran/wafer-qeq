# Saved-control-only implementation gate

Prepared for parent review; no actual source preparation or solver case has run in this namespace. `PLAN.md` remains unchanged. All earlier source, failed tests and experimental evidence are preserved.

The numerical core and placement files are byte-identical copies of the reviewed `standard_partition_solver_v1` versions. The fresh `inputs.py` retains the original source/reference/membership pins. Its explicitly named `approved_partial_capture` authenticates the partial METIS evidence and returns only six adverse-case records, elapsed partition time and input hashes. It does not return numerical memberships. The completed-screen adapter in the original namespace remains unchanged and continues to reject this partial capture.

The parent custody root is `standard_partition_screen_v2`. The seal schema is `saved-control-partial-partition-custody-v1`, status `PASS_AUTHENTICATED_PARTIAL_RETRIEVAL`. It covers all 58 retrieved files plus the retrieval manifest, partial audit, auditor source, package identity and two launch metadata files: exactly 64 files. Operation, retrieval and audit hashes are pinned in the adapter. The two CUT outcomes are independently recounted as ineligible; VOL's clean timeout and the absent final three cases remain explicit. Returned labels are never used to construct a preconditioner or ownership map.

The preparation uses only Jacobi and the three saved exact-r3 controls, in the fixed order. The numerical recurrence, arithmetic order, quality thresholds and stopping rules are unchanged. The full adverse six-case ledger and `standard_partition_comparison_complete=false` are included in preparation, batch intent and batch result. A failed batch preflight cannot authenticate that ledger and instead records it as null, with the comparison-complete flag false.

Each child receives at most 120 seconds, further limited by both the original shared 900-second ledger and this continuation's 480-second allowance. The inherited partition charge remains 126.38024930197571 seconds. Cleanup and process termination overhead, if any, remains charged in actual wall time rather than silently discarded. Missing/malformed child results, wrong case/preparation identity, nonzero exits, errors or timeouts stop without retry. Completed cap cases may proceed to the next fixed control.

## Offline tests

- `tests-scope-v1`: 14 synthetic ledger/fake batch tests pass, including all adverse states, unchanged time accounting, exact four-case order, no METIS eligibility, failed custody before source preparation and inherited fail-closed child gates.
- `tests-core-v1`: 14 copied tiny numerical/placement/accounting tests pass, with matrices no larger than 12 rows.

Neither suite launches a real child process, source solver, source preparation or METIS call. The synthetic scope tests are not an actual-capture validation run. Independent adapter review and the parent's source-preparation approval remain required.

## Current source identities

| File | SHA-256 |
|---|---|
| `inputs.py` | `67b4abf081c05242cfe5336c2939deb9eb886f1b1063e88bf65404bfd2dbf53f` |
| `screen.py` | `73ea09922ccd7259b82f20b2dc4b904adc3e824874ce2cbb78083c123a5b9208` |
| `solver_core.py`, exact copy | `b6b1045b814cc94ba8f29324f4dbda71074e6a2087e8c02bd836c2d0141897cf` |
| `placement.py`, exact copy | `91dae9a491bf0ccd533896180c1947b4a3fdd9c7dfd45e8fafd0b0b5877adde5` |

The parent has prepared `parent-custody-v1/custody.json`, SHA-256 `12702e34a0ef9ab3f8211eb872e7dedee07d7aaee841e28f0b6834c0c22505a1`. This note records its identity; it does not execute its adapter or grant execution authority.

## Parent execution interface after review

```text
python -B screen.py prepare --partition-root ../standard_partition_screen_v2 --custody parent-custody-v1/custody.json --custody-sha256 12702e34a0ef9ab3f8211eb872e7dedee07d7aaee841e28f0b6834c0c22505a1 --output NEW_PREPARATION
python -B screen.py batch --preparation NEW_PREPARATION/preparation.json --preparation-sha256 REVIEWED_SHA --output NEW_BATCH
```

The parent must authenticate and review the created preparation before the second command. These controls can improve baseline accuracy and accounting on one source frame. They do not finish the standard graph-partition comparison or establish device speed, chemical accuracy, full memory fit or novelty.
