# QEQPH parser and reporter

Run after the diagnostic's complete local evidence retrieval:

```powershell
python -B overnight_research_20260910/sdk_principal192_diagnostic_v1/review/parse_phase_log.py --output overnight_research_20260910/sdk_principal192_diagnostic_v1/review/actual-phase-report-v1
```

The output directory must not exist. The parser writes `report.json` and prints a compact summary. It imports NumPy for the authenticated local NPZ input dictionary, not any SDK/runtime module. It performs no network access or scientific solve.

Before reading the log, it checks the fixed package SHA-256, all package members, the source PE pin, fixture and arrays pins, recorded launch package identity, successful evidence-transport status, all returned-archive member hashes, equality with extracted evidence, equality of packaged and preserved source/input bytes, and the relevant preserved-inventory entries. It records the log and returned-archive hashes. Authentication failure produces an explicit failure report and exit 2, with no progress conclusions.

`PARTIAL_DIAGNOSTIC_LOG` is an expected valid outcome for a kernel timeout. It does not mean numerical correctness or liveness passed. `COMPLETE_EVENT_SETS_OBSERVED` means the expected local event sets were seen on all PEs; completed host readbacks and their numerical validator remain separate requirements. `LOG_CONTRACT_ERRORS` retains records while highlighting malformed lines or local sequence errors.

The report contains:

- All parsed records with source line numbers, original line text and simulator prefixes.
- All unparsed/general and malformed lines, including reasons for rejection.
- A record for every one of the 64 PEs, including completely unobserved PEs.
- Local sequence continuity, duplicate event IDs, cap markers, missing expected events and last observed event.
- Event-11 cursor analysis against each PE's actual active sorted column dictionary. It evaluates the frozen source's local-loop selection, reports unconsumed local columns or predicted negative input-index columns, and distinguishes a pending compute count whose cursor is nevertheless applicable.

Events are grouped by PE and local sequence. No cross-PE global ordering is inferred. A missing record, truncated log, cap marker or instrumentation-induced schedule change limits interpretation. Cursor analysis is a source-level prediction from the observed call-site snapshot, not a direct memory-access trace or an explanation of the uninstrumented timeout.

`test_phase_parser.py` passed 13 tests; evidence is preserved in `parser-tests-v1/`. Tests cover partial and complete event sets, cross-PE interleaving, local duplicate/gap/reorder errors, malformed/range errors, cap behavior, cursor hazards and non-hazards, local package/schema identity and an authentication-failure path. They do not substitute for the upcoming actual evidence parse.
