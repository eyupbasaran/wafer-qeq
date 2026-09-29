# Prospective ABI30 static audit

Each arm is audited separately with an explicit typed policy (`0` all-compensated, `1` ordinary Hp / accurate Hq). Root owns compilation, retrieval, receipt verification and acknowledgement. This local audit cannot admit runtime by itself.

The final producer is `audit_elf_v2.py`, SHA-256 `d4069a7874cc295cd7a498cf959e8da597faa9aeca3d1ebbf2758145d91c5132`. It authenticates its preserved v1 source (`c47124a71157f07eb8bdc6f49f24e9fe270aeef88fd346712043c37f8a669f01`), the two old CHO105 audit sources and both existing ELF parsers. It joins the exact selected manifest and compile parameters to the independent common-source review (`a71babaf38811cea398f2726d0ad8771fb08b507fa7d22f1ee8018a3bfb2d64e`).

Required evidence:

- All 44 retrieved source files equal the selected manifest and the common source inventory.
- The actual build contains exactly 35 compute ELFs and the original 14 I/O ELFs. All 49 retain the unchanged 48,128-byte static/load ceiling.
- All nine matrix objects in every compute image match the complete expected payload: 315 objects, 67,410 bytes, 35 unique logical owners.
- Each compute image contains one aligned 32-byte `arith_status` object with all-zero ELF initialization. File-backed zeros and PT_LOAD zero-fill are recorded separately. The RPC metadata contains one correctly typed arithmetic-status export within 42 data exports plus `start`.
- Source and build inventories remain unchanged over the audit. Existing actual coefficient-flip and wrong-matrix-extent negative checks are retained.

Output schema: `cho105-selective-static-audit-v1`. Successful status: `PASS_LOCAL_CHO105_POLICY_ALL35_INITIALIZED_ELF_STATIC_AUDIT`. New fields are `abi:30`, `accumulation_policy`, `compiler_params`, `arith_status_objects:35`, `arith_status_bytes_per_image:32`, `all_arith_status_initializers_zero:true`, and per-image `arith_status_object` records.

The transpose-plan proof remains an authenticated source proof, not direct compiled instruction verification. ELF object addresses and RPC declarations do not prove runtime placement. Dynamic stack safety, scalar arithmetic, loaded matrix persistence, full lifecycle and numerical endpoint remain unproven here and require their existing later checks.

Before any actual ABI30 build audit, six grouped local tests passed in 0.199 seconds. The first static-test capture is preserved: its failed assumption required NOBITS objects wholly beyond `p_filesz`; the SDK's actual prior ELF stores BSS zero bytes in the file-backed load. V2 accepts that representation while checking every loaded byte is zero. No numerical or memory limit changed.
