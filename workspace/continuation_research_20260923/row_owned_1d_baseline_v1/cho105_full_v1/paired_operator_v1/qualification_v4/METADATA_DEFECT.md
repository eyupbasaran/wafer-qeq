# Exact preserved compiler-metadata defect

Compile-v3 succeeded with 35 ELF images, maximum low-memory end35952 bytes and all13860 CSR initializer elements verified. Its authenticated `operation.json` contains a malformed62-character `input_arrays_sha256`. This field is incorrect metadata and is not a valid SHA-256. No compiler record is changed or reinterpreted as valid.

V4 admits only receipt `5c9c5c307c30b42731aafd9a1ebf34d460aeeca41203af0a6a1ec81409e07779` and exact operation bytes SHA `29c5a0eea06d9bdcbd45ddd00515033c75bb98cac5736c5f67c0840d923e89f3`. It independently authenticates the real archive's64-character digest from candidate-v2, the complete source/candidate/receipt/ACK joins, and replays the complete ELF memory and CSR initializer checks. The generated remote verifier preserves the defective record, binds its exact bytes and receipt, and separately checks the correctly pinned candidate matrix identity. It reports that the record defect exists.

The simulator driver, arithmetic checks, IDLE5, fixed input archive, eight H/eight SUM calls,113 readbacks, fit threshold and watchdogs are unchanged. No recompile or native run is performed to prepare this adapter. Any other receipt, operation bytes, malformed value or matrix mismatch is rejected. The v3 local preparation failure and all original evidence are preserved.
