# Independent diagnostic-operation review

Verdict: **44 local test cases passed. No concrete prelaunch blocker found.**

Authoritative test result: `operation-tests-20260909T234457133132Z/result.json`.
Test implementation: `test_diagnostic_operation.py`, SHA-256
`8603ca009941ffd7ad4317a4b21eb5dfc4d2b8b6ef6750c5c676deebb0ba644e`.

The final operation files were read completely and remained unchanged:

| File | SHA-256 |
|---|---|
| simulator_driver.py | b922b496efdf5529cd5cf692b602655fc7f0f736badef8277c9d23abe438f175 |
| remote_runner.py | 478ebf6062a48573cd5560c472efaa7d5045a4b2c63ba17385a07e4ead84828f |
| launch_tiny.py | b3ca0eaeac8dbffdf53fb1c93f25cfc279a6ef5e937a3235d17b5cb62ffd94f4 |
| elf_gate.py | 6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833 |

The fixture manifest is pinned to
`e86e2d4e397ac37aa387bb9767f4baf2aa6807736668c8d6d2192664b531889f`;
its arrays are unchanged from the audited native principal192 fixture.

The mocked success path executes one `f_enable_tsc` setup and one `f_spmv`
for s, with 22 raw captures, 35 operations and 78 host-stage receipts. Only
192 SpMV output scalars are tested. Neither timing buffers nor a second
SpMV call are read or launched. The nine matrix fields are echoed before
and after the call; one output sentinel and the input before/after are
checked. Exact dyadic gamma34 acceptance is independently exercised at
the inclusive boundary and one representable value outside it. Wrong
shape/dtype/ownership, input and matrix corruption, no-op readback,
nonfinite/subnormal output, SDK failures and partial capture are rejected.

The orchestration tests use fake processes exclusively. They confirm one
compile and conditional runtime request, no retry, memory/deadline gates,
180-second compile/runtime bounds, 450-second runner, 600-second SSH wait,
and the 650/600/450-second nested deadline guards. Sampled log-cap tests
cover exactly 1 MiB and exceeding it, TERM/reap, and TERM timeout followed
by KILL/reap. Existing trace-cap and monitor-exception tests also passed.
These are sampled termination thresholds, not hard disk quotas. Archive
tests reject parent paths, duplicate entries and mismatched hashes while
preserving failed captures.

The first local run, `operation-tests-20260909T234442243708Z`, is preserved.
Its seven failures were the same test-harness initialization issue:
NumPy's lazy testing import queried Windows platform metadata, and the
all-process-denial mock blocked that query before a process was created.
The harness now loads that utility with its irrelevant `platform.machine`
metadata mocked. No operation code changed between the two local runs.

This review does not establish CSL compilation, device liveness, numerical
output, observer equivalence, completed device timing or peak memory use.
The observer source review is separate; logging can change scheduling and
static/stack use. The actual build and runtime evidence remain required.
