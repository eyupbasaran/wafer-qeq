# Local screen orchestration review

The offline orchestration gate passes after two concrete failure-handling corrections. Source preparation and source solves remain unexecuted. This review does not replace the independent numerical-core review or the parent's authentication of the real partition capture.

## Findings and correction

The original batch driver advanced after any child return code of zero. A missing result, a reported numerical failure, or a mismatched case/preparation identity could therefore reach the next case. Malformed JSON and process-launch errors also escaped before the elapsed budget and final batch record were written.

The parent approved a narrow correction. `run_batch` now requires all of the following before advancing:

- Return code zero.
- A parsed object with status `PASS_TIGHT_JOINT_GATE` or `CAP_WITHOUT_TIGHT_GATE`.
- Exact case ID and parent-reviewed preparation SHA-256.

The digest in the batch record hashes the exact bytes parsed. Missing, malformed, unexpected or mismatched results preserve their captured files and stop the batch. Launch failures and timeouts stop without retry and retain the elapsed ledger. A preflight failure records an unknown budget and unknown case inventory as null; it does not invent an authenticated balance. Capture/output-guard failures also stop. If the storage medium cannot accept the final batch file itself, the process cannot guarantee a final record; existing files remain preserved.

No numerical recurrence, threshold, membership, source authentication or custody eligibility rule changed. The custody adapter recomputes objectives and cardinality from the returned labels, checks the six-case ordering and call counts, and reconciles partition time with the remaining shared budget. Its approval comes from the parent's pinned retrieval adapter, not from a result's self-reported status alone.

## Preserved evidence

- `preserved-before-orchestration-fix-v1/screen.py` is the byte-identical original, SHA-256 `151e8df9793dc2bbad6eda0ad0928a2e079b7f2999083b3aa7d7440e3b1c1268`.
- `orchestration-tests-v1`: 22 tests, eight failures exposing the original defects. Kept intact.
- `orchestration-tests-v2`: the same 22 tests pass after correction.
- `orchestration-additional-tests-v1`: five preflight, capture-collision and output-bound/error tests pass.
- `tests-v4`: the 14 existing tiny numerical/placement/accounting tests pass with the corrected orchestration source.

Tests use fake subprocesses and a six-vertex synthetic custody fixture. No real child process, METIS call, canonical-source preparation or source trajectory is executed by the orchestration tests. The existing numerical tests use matrices no larger than 12 rows.

## Current identities and limits

| File | SHA-256 |
|---|---|
| `screen.py` | `7285d9b40707262581959d0d8e9a8500bd9e4dbc0e39a6c6e1eca8d0bb14a039` |
| `inputs.py`, unchanged | `2d66537444b9bab2253618a2b9746c1df99601319a1db3dbc135ee79a46f622a` |
| `solver_core.py`, unchanged | `b6b1045b814cc94ba8f29324f4dbda71074e6a2087e8c02bd836c2d0141897cf` |
| `placement.py`, unchanged | `91dae9a491bf0ccd533896180c1947b4a3fdd9c7dfd45e8fafd0b0b5877adde5` |

The shared 900-second ledger includes partition and local solver subprocess wall time; preparation and tiny tests are reported separately. Each solver child receives at most 120 seconds or the remaining balance. Resource checks are sampled RSS/output checks, not hard OS quotas. Their failure stops the fixed batch, and omitted cases must remain explicitly unrun. Successful host controls would establish a standard-baseline result on one source frame; they would not establish device latency, physical accuracy, memory fit or novelty.
