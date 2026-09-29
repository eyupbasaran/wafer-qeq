# Full-water operation: observed failure and evidence recovery

The recovered status records classify the scientific operation as `FAIL_RUNTIME`. The compiler exited 0 after 357.510 seconds. The single requested runtime session reached the first blocking D2H read of `staged_bits` and exceeded its runtime budget; the runner recorded return code -9, timeout true, and 910.003 seconds of orchestration time. These are host durations, not performance measurements.

The host entrypoint launch call returned immediately before that D2H call. This does not independently establish completion of the device kernel. `runtime-output` was empty in the second read-only record recovery. The simulator log reports 1,406,268 cycles before stopping on SIGTERM, but this incomplete execution must not be treated as a completed SpMV timing. The trace-state record reports no trace directory and zero trace bytes. There is no validated full-water numerical output.

The later recovery problem is separate. The original local SSH capture reached its 1750-second timeout with no captured archive bytes. A subsequent read-only process observation found the original bootstrap PID 17286 sleeping in `anon_pipe_write`; descriptor 3 referred to `arrays.npz`. This is consistent with a bootstrap blocked during archive transport. It does not establish the initial cause, a device deadlock, or a FIFO-file bug. The scoped census did not find exact-root SDK/compiler/runtime processes.

Ordinary FIFO and socket entries would be excluded by the original `Path.is_file()` selection. That function follows symlinks, and the original hashing and tar operations reopened paths; neither behavior is a suitable guarantee for recovery. The existence of the old retrieval manifest also means the original pre-archive hashing passes completed.

## Fresh read-only recovery contract

`recover_binary_evidence.py` authenticates the existing retrieval manifest (SHA-256 `53fd53f0e031a5c913a495166031b90d430dcc749ffce4a0c38370fdce499e10`) and preserved inventory (`a9ec952296442932f897acba81aa2ae5d66609b4160a84e84e86299bca6a974a`). It opens only explicit manifest-selected evidence paths, excluding the ephemeral `wio_flows_tmpdir.BStGdj/wio_flows.json` member without opening that subtree. Both old manifests remain preserved and are returned verbatim.

Each remote path component uses descriptor-relative, no-follow opens; the final open is nonblocking and must pass an owned-regular-file, exact-size `fstat` check before any read. The bytes transmitted through a manually constructed USTAR member are hashed as they are read. Identity, size, mtime, and ctime must remain unchanged. No recursive tar path walk or passwd/group name lookup is used. The extra recovery manifest exists only in the output stream. Remote limits are 32 MiB per file, 128 MiB total selected payload, and a 180-second alarm. The sole local SSH process has a 240-second timeout and keepalive settings; there is no retry.

The local receiver validates all member paths, types, sizes, duplicates, exact original hashes, and recovery metadata before creating a fresh extraction directory. A failure preserves its exclusive capture and status. The process does not invoke packaged scripts, SDK tools, a runtime, or remote signals, and does not write remote files.

Eleven offline tests passed in `recovery-tests-v2/result.json`. These include mocked POSIX open semantics, malformed archives, changed metadata/hashes, and one-process timeout/failure behavior. They are not an executed remote recovery or a proof about all Linux filesystem races. The prior `recovery-tests-v1` test-loader failure is retained. Root owns review and any execution.
