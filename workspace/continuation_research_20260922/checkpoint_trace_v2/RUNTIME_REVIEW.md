# Trace v2 local runtime controls

Local preparation and tests only. These scripts have not prepared a runtime
package or contacted the VM. Every v1 source and evidence file remains preserved.

The v2 candidate removes the redundant `h_mode == 1` predicate from the logging
helper. Both logger calls remain inside `compute_block`; its call sites are the
validated Q_READY carry path and the mode-1 receive callback. Six source tests
passed. All numerical operations, routing, protocol decisions, input bytes,
marker formats, and exported ABI remain identical to v1.

The runtime adapter pins the original checkpoint runtime builder and driver,
then derives fresh trace2 namespace/job identifiers and the exact v2 candidate.
The five-array driver changes only its admitted candidate schema. Generated
controls are syntax-checked before exclusive output creation.

Bounds are 3600 seconds for the runtime command, 3780 for its runner, 3840 for
the remote outer process, 4200 for transport, and 4500 overall. Core dumps and
simfabric traces stay disabled; retained host logs are capped at 8 MiB and
`sim.log` at 1 MiB. Process-group ownership and bounded teardown are inherited
unchanged. There is one SDK session, one start, and no retry.

The process supervisor reads at most 65536 new log bytes per poll. It forwards
only complete newline-delimited QTR lines, preserving the original cycle prefix
after `TRACE_MARKER`. File replacement/truncation, lines over 2048 bytes, and
more than 400 markers fail the monitor. At teardown it performs at most 16
bounded final reads. The complete retained log, not forwarded stdout, is the
authoritative input for independent parsing.

The pipeline requires complete authenticated retrieval before guard
acknowledgement. It then parses the preserved log regardless of whether native
readback completed. Timeout remains explicit in the returned operation; valid
partial markers can produce a diagnostic-evidence pass but never numerical,
convergence, speedup, or deadlock certification. Incomplete retrieval prevents
acknowledgement and parsing.

Fourteen runtime-control tests passed in `runtime-control-tests-v1`. They cover
the bounds, fresh namespace, closed source identities, schema-only driver change,
single launch, streaming limits, partial lines, duplication, truncation/replacement,
bounded final reads, timeout parsing, and incomplete-retrieval safeguards.

`prepare_runtime.py` must not run until full compilation, all-owner static
inspection, retrieval, and guard acknowledgement pass. It authenticates the
actual `full-compile-v1/inspect_elf.py` against the audit producer. The static
limit remains 48128 bytes with 1024 bytes reserved. No failed selected build may
be run. The root agent owns all compilation, host operations, and any later launch.
