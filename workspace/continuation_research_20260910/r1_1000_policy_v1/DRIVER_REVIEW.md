# Reference-free driver handoff

The unchanged core (`d8b43c4e...`) and blocked model (`6091dd01...`) are
byte-identical copies from the previously reviewed continuation source. Only
the new surrounding driver/input binding and resource accounting were authored.

`driver.py` SHA-256:
`38d4627f3c8e5c912b7a1034a696e756b040db7437e8f889a2aba539d62e6d02`.

The entrypoint requires explicit `--bundle`, `--bundle-sha256`, `--plan`,
`--plan-sha256`, `--arm csr|pairwise|blocked`, `--output` and
`--allowance` (at most120 seconds). The parent watchdog enforces whole-process
time, CPU, memory and termination; cooperative inner checks are not a hard
bound on a stalled library operation. The root orchestration enforces the
fixed cross-process arm order.

The bundle is closed to three files. Its new case and schema are checked;
the matrix nnz comes from its authenticated manifest. Solver vectors contain
only FP32 chi/B/w. No old matrix counts, endpoint, reference, H64, unused budget,
or closed execution cutoff is present in the new driver.

Every started arm records `candidate_invocations_started=1`. The driver launches
no child process. All `core.arrays(state)` values are saved, including blocked
partials; counters, events, stop status and available partial traces are retained.
Cap and numerical breakdown are scientific dispositions, without implying a
successful answer. Infrastructure and evidence failures are separate.

Six synthetic test groups passed in both recorded invocations. The final run
adds exact invocation-counter checks. Tests used tiny/mock arrays and a mocked
core; no actual policy, large matrix, source trajectory or reference was read.
The total complete invocation wall time was1.2237361 seconds; recorded process
CPU was0.953125 seconds. Conservatively charge2 seconds to this component's
10-second preparation/test allowance.

This source review does not qualify an actual evolved-case solve, a true-residual
or charge-error gate, native SDK association, or Cerebras performance.
