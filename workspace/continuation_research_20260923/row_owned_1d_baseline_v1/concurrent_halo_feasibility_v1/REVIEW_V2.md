# Final source delta for the one prospective construction

No production construction has been executed. The reviewed routing algorithm, demand sets, storage census and asynchronous simulator are unchanged. This additive review note records only the requested final validation/provenance delta; `tests-v1` remains intact.

## Semantic diff from the first reviewed draft

- `schedule.py`: adds `topological_summary(graph)` and `dependency_dag(schedule)`. The latter independently joins each send/receive descriptor by `(axis, stage, source, destination)` and exact ordered columns. Edges encode both per-stream direction order and the previous stage's two stream retirements. Empty streams inherit prerequisites. Kahn traversal rejects cycles, including self-cycles. The reported longest path is an abstract message-event count, not a timing prediction or finite-router proof.
- `test_schedule.py`: each existing schedule exercise now requires that DAG to be acyclic. One additional test rejects a three-event cycle and a self-cycle and verifies a three-event chain. Before tests, stdout records the exact schedule/test SHA256 identities actually imported. Ten tests pass; all prior tiny cases, two epochs, RHS widths and callback orders remain.
- `run.py`: joins `full_memory` length/hash to the exact pinned compile receipt's `files['memory.json']`. Before loading the production matrix it authenticates the passed `tests-v2` capture and its tested-source identities, then creates exclusive `intent.json` recording source/test hashes, fixed input pins and policies. The full schedule records its DAG result. All source/test and pinned input bytes are checked unchanged before result publication. Source identities now come from that prospective intent, not only a post-outcome hash.
- `PLAN.md`: documents the DAG scope and prospective identity checks. No relaxed scientific/resource claim or algorithm change.

## Final identities

| File | SHA256 |
|---|---|
| PLAN.md | eb0997afc89f99066858acbf84b1e860a5196d558bf6761d920702a844cdf18d |
| schedule.py | 1564646891d65517ec0e1b263a1d009906d77932e348ca7c65f55e8315a6ee79 |
| run.py | dd2378f2f2b58b739bde155e37aae3373839afda93eacb738e02bcf487412b7f |
| test_schedule.py | 096381927bfc64e97864ca0721ecf427cd1180530d4e74bc4aaa3e65fcf8280f |
| tests-v2/result.json | eda27ff4942ad4355223cc9790f6709fe174843a9264de17fd58f4604b24e568 |
| tests-v2/stdout.txt | 952928ae29f97605041f3741819729ce4989d2075f3aeb6dcbaac3a47e4e29e4 |
| tests-v2/stderr.txt | 1cdcbef91ef85765b2d6be85d1236db6b7b72ae479d3e37349c2025ea114bfed |

Bounded local capture: 10 tests passed, exit 0, known terminated, no failure, 0.340576 s wall time. No SDK, network, native runtime, solver trajectory or full-matrix schedule construction was executed by these tests.

Production remains a separate root-approved, single 120 s construction into a fresh output. Neither acyclicity nor either selected callback order proves native finite-queue liveness or compiled fit.
