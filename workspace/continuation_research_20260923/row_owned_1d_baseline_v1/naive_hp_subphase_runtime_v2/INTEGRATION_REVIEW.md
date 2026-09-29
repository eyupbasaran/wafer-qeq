# Generated profiling host preflight

`test_integration.py` executes the generated `remote_once.main()` using an
in-memory Linux filesystem and API stand-ins. The real closed package and
compiled-source provenance checks remain active. All subprocess entrypoints
are forbidden. The only SDK-command boundary is a stub returning a deliberate
known-terminated failure; this is neither SDK execution nor scientific evidence.

The four tests cover real nested preparation imports, the intended UID1000
path through exactly one 2400-second command request, rejection of UID35/999/0
before that request, and tampered/extra provenance rejection. The fixture uses
the actual frozen profiling candidate manifest and source inventory, with
synthetic compile/build records and mocked ELF inspection.

`integration-tests-v1` is preserved. Its one failure was a test-environment
path mismatch: importing Linux SDK path constants on Windows had constructed
Windows paths. The stand-in now maps those two constants to PurePosixPath.
`integration-tests-v2` passes all four tests in 0.60 seconds under a 120-second
watchdog. No preparation or operational control directory was created.

The final deferred preparation must bind this test source, the pinned CHO
mock helper, and the passing v2 capture as local qualifications when the actual
stable CHO ABI6 predecessor is known. Current v2 predecessor pointers are still
source-only and must not be treated as the final queued operation. This test
does not establish actual Linux/SDK availability, emitted-memory fit, device
progress, output correctness, or profiling results.
