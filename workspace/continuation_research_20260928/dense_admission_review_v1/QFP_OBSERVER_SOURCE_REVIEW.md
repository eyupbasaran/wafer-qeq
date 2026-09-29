# Read-only QFP observer review

28 September 2026. **GO for diagnostic source use only**, at observer SHA
`677e402eb335eb7e0375f7487d5cef4b708859a0bef52551cac0025a32ff5db0`.
The reviewer read `dense_longrun_1700_v1/qfp_observation_v1/observer.py`, its
README and all seven synthetic tests. No test, query or remote action was run.

The generated script requires the exact launched namespace, boot, manifest hash
and three preserved owner records. It reads only identity/proc data and five
allowed log paths. Each log is bounded to a 256 KiB prefix and disjoint 64 KiB
tail, with conservative partial-line exclusions and byte-region hashes. Log
growth is reported; replacement/shrink checks do not pretend to prove append-only
content. Owner identity mismatch is explicit health data, never silent liveness.
There is no write, spawn, signal, packaged-code import, retry or polling loop.

The saved author result of seven passing tests is synthetic evidence, not Linux
qualification. Root's bounded SSH capture remains the external wall-time limit.
`PASS_READ_ONLY_QFP_SNAPSHOT` certifies only that this diagnostic observation
completed its checks. Buffered, repeated or truncated markers cannot prove a
hang, exact per-H wall time, numerical acceptance or process-group termination.
Terminal collection and ACK must continue through the existing custody path.
