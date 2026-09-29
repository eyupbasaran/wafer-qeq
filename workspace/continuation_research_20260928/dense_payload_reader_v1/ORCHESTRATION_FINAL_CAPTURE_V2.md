# Final synthetic orchestration regression

The unchanged eight-test orchestration suite was run once more after the
separately reviewed fallback/helper source change. No production file was edited
by this reviewer. Previous captures and mapping reviews remain preserved.

- Adapter: `0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6`, unchanged before/after.
- Provenance source: `de730283fb98e338f63c7d07a3ee6c3375f704bdaa07da93d407844dd9a9d2a9`.
- Unchanged test source: `95c47236f04865422cc4a1f301eeb37124dbf4554d0c1a3cd68a93b13f6bb6bb`.
- Capture: `dense_runtime_tools_v1/orchestration-tests-capture-v2/result.json`, 445 bytes, SHA-256 `099cbd4ff28525076cab3f9b363bac98db79da8027741aad5cfcb93536886b73`.
- Eight tests passed, zero skips; one process, return code 0, known termination.
- Wall time 29.4253743 s; CPU time 27.96875 s; budget 120 s.

The coverage and fake-only scope remain those described in `MAPPING_REVIEW_V2.md`.
These tests intentionally substitute the bootstrap generator and never execute
generated remote code. They test orchestration/mapping and consumed-byte joins,
not signal delivery or fallback termination behavior. The latter has separate
source review and helper tests. No actual scientific payload, prospective trust
or authority record, solver, SDK, VM or network operation was used here.
