# Callback source-test closure

The source-only `reader.py` is frozen at SHA-256
`d15fc55f563180a4e4fbd7fa09ee814c9159351d8ed49f86f339d4488b3916b6`.

The initial 27-test synthetic suite passed. The preserved `test_reader_v2.py`
inherits that suite and adds six explicit reviewer-requested cases. Its one
bounded process passed all **33 tests, zero skips**, with return code 0,
confirmed termination, 0.307617 s wall time and 0.265625 s CPU time. Source,
test and capture identities are in `SOURCE_FREEZE_V1.json`.

The run used Windows CPython 3.11. The capture's Windows executable path and
completed (non-skipped) Windows-only drive test establish that platform. POSIX
open flags received source review, not an actual Linux execution test.

Tests exercised actual ordinary Windows files, actual hard links, same-size
replacement, directory rename/recreation, post-read/context-exit mutations,
mapped unrelated sibling updates, read-only file `lstat/open/fstat` joins,
exact and exceeded limits, duplicate mappings, noncanonical paths and census
changes. Reparse/symlink/special-file metadata and unstable handle identities
were deliberately modeled through mocked stat results; no privileged junction
or symlink creation was attempted. The Windows mapped-network-drive refusal
was tested by mocking `GetDriveTypeW` before any filesystem access.

Network socket creation, child processes and shell invocation were blocked
inside each test process. All fixture writes were in automatically removed
synthetic temporary directories. The test suite did not inspect a scientific
payload, generate a package/trust binding, or invoke an SDK, solver or reference.

The final closure checks detect observed changes. They do not prove immunity
to a privileged writer restoring metadata. Consumers must authenticate returned
bytes against frozen hashes and retain their own actual-byte packaging custody.
