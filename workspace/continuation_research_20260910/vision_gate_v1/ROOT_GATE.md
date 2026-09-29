# Root review and one diagnostic

10 September 2026. Reviewed PLAN.md, diagnose.py and all six independent
synthetic test groups. Tests passed without actual checkpoint reads or solver
execution (0.344 CPU seconds). The final changes after that test run only
clarified the higher-precision Hq control and expanded product-range reporting;
the tested arithmetic routines and online decisions are unchanged.

Bound files (SHA-256):

- PLAN.md: f275cc002678557bbbaeec2b73456f32a616cc8599a1abf20225b83fe4551491
- diagnose.py: 3fa978732d4547b90be9d79c18ba4d769c3ef53836bdb7a52d73555510a7b44f
- test_diagnostic.py: 0052b7845808d1314507c581c404ac9ac7d06a1e9d9d6eb72098f4a145a5b2cc
- independent-tests-v1/result.json: e1bb8016e8cea2968e4adcdbcf96fa58fb7d3569867c62c5f7613c348570503e

Proceed once with the fixed all-54-state local diagnostic, using local_once.py,
120 seconds whole-child CPU/wall, single-thread libraries, new run-v1 and
evidence-v1 outputs. No VM connection or solver trajectory. A failure is
preserved and does not authorize a retry of this operation. This diagnostic
does not establish native arithmetic, charge certification or device speedup.
