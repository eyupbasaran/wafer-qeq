# Runtime adapter handoff, 26 September 2026

The root agent prospectively changed the primary pair to the natural-CSL
Neumaier implementation before either runtime launch. The original
`dense_runtime_v1` local package is preserved and **must not be launched**.
Fresh actual compile admissions must be used for new runtime-v2 namespaces.
The source change does not weaken the exact bitwise oracle or change the
portable harness protocol.

## Completed local verification

- `tests-v2`: 12 tests passed, process wall 0.140663 seconds; no remote connection.
- `prepare-dense-v1`: actual original dense compile/ACK/ELF-proof joins passed,
  process wall 13.541467 seconds; no remote connection.
- Preserved original package has 1,058 members, 36,942,774 compressed bytes,
  and 1,018 exact original compiled files.
- Original compile receipt: `21a14c83de0d59186595597c8f7d7d5c20f49cf230299f969107154c6c414738`.
- Original initializer replay: `7c01d0833269df594c856662ed6df827d4f1922a42f88f0ef6c56e833b1d4b88`.

Final implementation SHA-256 values:

| File | SHA-256 |
| --- | --- |
| adapter.py | 1a7bcceeddec65fbf69ec0e4378a26a50db3029c6071075285ea8dc8c911a90a |
| remote_runtime.py | bd29d0ae7872785b2a526656355bc9b8ca278b3fbe83e7ba4a456f884a68f4fc |
| provenance.py | 8b0fd7e0d109a6d31693207501d42cce0fdb13915d0dc08ef4a39295a776fd95 |
| preserved original dense package | 29140bb5c92a16af421c2b77a07a71624cc27b744e9398cc9a9f25384890c3fe |
| preserved original dense bootstrap | 58609db851aa51a47c10a9dcf6347ffefb1e4fdfd95cbe0ecf8b91af0f720f1f |

## Remaining root gates

1. Review the adapter, especially bound/deadline, exact proof joins, preserved
   compile ACK, and sampled-static fault model.
2. Prepare only after the new natural-arithmetic compile/ELF proof/ACK passes.
3. Launch only from root, after confirming no other managed compute operation.
4. Retrieve complete native custody and perform independent all-6,000 output,
   lifecycle/status and root-clock audit before comparing device cycles.

Readback success proves neither solver convergence nor a publishable result.
The operator comparison remains setup plus two H applications. A longer reuse
break-even estimate remains a hypothesis until a separate prospective run.
