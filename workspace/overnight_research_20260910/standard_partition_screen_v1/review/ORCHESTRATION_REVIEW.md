# Independent CPU partition orchestration review

The reviewed revision has no concrete prelaunch blocker identified by this review. This is a source and mocked-control-flow gate, not an actual remote execution result or a numerical/partition-quality result.

## Frozen sources and evidence

- `remote_runner.py`: `99c9247e86ea835cd37ca51ec16a850c3a196e081a510844ce1e01b926c3726e`
- `launch_partition.py`: `b815d6df5d95983136e7b1341d7f5d3bf5ee5194db85b02e87fbd605f425fd05`
- `prepare_dependency.py`: `92bbc3892ab78e77904026c199d7a4f0bfe43818ff79f925c1e77c2ea5c2e024`
- `partition_common.py`: `8c958b0f5a54ed712da3893ee9a95a6f288183a3139e9403d07af5cf1ea771ea`
- `partition_case.py`: `f39081d043176c8ad18cf2be1020e14d73d91854d29383b2d2a00b8cd7b28178`
- Dependency manifest: `38afeaed41a7885a78075773c289543fc7c39b5348290afab0f16464cbbba983`.
- Final local tests: `independent-tests-v4/result.json`, **21 passed**, zero failed or errored. Earlier evidence remains preserved; v1's four errors came from a Windows test mock missing Linux `SIGKILL`, not four demonstrated runner failures.

## Reviewed guarantees

The launcher makes one OpenSSH process with `ConnectionAttempts=1`; failed transport is captured without another attempt. Local and remote namespaces are exclusive, packages are hash-bound, archive members and retrieval manifest closure are checked, and returned files are created without clobbering. The embedded bootstrap was constructed from the actual launch f-string and parsed as Python, without executing a connection.

The runner extracts eight authenticated wheel files into its own namespace; it neither installs globally nor fetches dependencies remotely. The fixed call ledger is three tiny METIS calls within one 30-second helper, then six separately bounded 120-second source graph cases. No compiler, simulator or QEq solver call is present in this operation. Source-case elapsed orchestration time is debited from the shared 900-second ledger; later local solver work does not receive a fresh 900 seconds. A failed process or result stops further cases. A cardinality-ineligible result is retained without a repair/repartition call.

Linux `/proc/<pid>/stat` parsing uses the final closing parenthesis, then the correct process-group and RSS fields. Per-command process groups are sampled for RSS and namespace output bytes. These are sampled guards, not hard OS quotas.

The final runner handles leader-exit races: a living same-group descendant after a normal leader exit prevents PASS and is terminated. Guard failures initiate owned-group cleanup even when the leader has already exited. A persistent census failure still escalates from TERM to KILL and fails closed. The direct child is reaped; zombies are not classified as running work.

The outer bootstrap now gives the runner 960 seconds, sends TERM, permits 30 seconds for its exception handler to unwind active-command cleanup, and then uses a flagged last-resort KILL with a 10-second wait. The normal command cleanup has two bounded 10-second phases. Mocked tests exercised the actual embedded outer-guard AST, including a nonzero runner return that still writes its receipt and proceeds toward evidence inventory. A mocked SIGTERM during the active command wait exercised its cleanup path.

## Remaining limits

An outer forced KILL cannot establish that a command in its separate session was also cleaned up. Such an outcome requires an explicit owned-process census before another remote operation; it must not be presented as successful complete cleanup. Likewise, a last-resort wait failure or transport failure can prevent a complete returned inventory. No source-only test can remove those operational contingencies.

No SSH, compiler, runtime, simulator, source graph partition or scientific solve was executed in this review. The local wheel check only extracted authenticated files into a fresh temporary review directory and did not import the binary extension. Graph/objective correctness is separately reviewed by the graph-owning agent and main agent; this note does not certify an unobserved partition outcome.
