# Generic paired-SpMV source review

The first case is one paired SpMV epoch on the fixed principal submatrix of exact-source rows 0–191, with three rows per PE on an 8-by-8 rectangle. It is an induced-matrix algebra diagnostic, not a separate physical QEq system or a charge solve. No timing, numerical convergence, repeated-epoch lifecycle, or scaling advantage is claimed.

## Frozen identities

- PE source SHA-256: `fe6d77d21cf323e40aeb0c7df0c8c0bbffa02cf0cf91dc47cf57d86e3d9682a2`.
- Layout source SHA-256: `4e9ce9ed67eb103fad7013ea09a14eb0d8de80ac117eb770b1c2635f0890d930`.
- Host fixture SHA-256: `f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766`.
- Imported collective PE/layout hashes remain `6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb` and `c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3`.

## Actual source array ledger

All declared application arrays use 32-bit elements. Common capacities are K_MAX=180, H_MAX=102, SEND_GROUP_MAX=40, SEND_ENTRY_MAX=75 and RECV_GROUP_MAX=40. F=12. These are uniform declared capacities; no owner-local active-size discount is taken.

| Array group | 32-bit elements | Bytes |
| --- | ---: | ---: |
| config, epoch, owned_bits, csr_rowptr | 16 | 64 |
| csr_value_bits, csr_slot_packed | 270 | 1080 |
| send_peer_packed, send_group_ptr, send_entry, send_phase_ptr | 149 | 596 |
| recv_group_owner_packed, recv_group_start_packed, recv_phase_batches | 53 | 212 |
| staged_bits | 210 | 840 |
| halo_seen, recv_group_seen | 6 | 24 |
| phase_counters | 48 | 192 |
| status, error_history, spmv_counts | 19 | 76 |
| config_result, final_collective | 6 | 24 |
| four paired output histories | 24 | 96 |
| TX, RX | 18 | 72 |
| collective, three two-lane arithmetic scratch arrays | 9 | 36 |
| **Total declared application arrays** | **828** | **3312** |

This is not a complete program memory total. It excludes 28 pointer aliases and their compiler-dependent representation/optimization, three arithmetic DSDs, three boolean state variables, one i16 phase variable, seven u32 state variables, imported library state, code, task tables, alignment gaps, and stack/spills. Actual compiled ELF sections and subsequent simulator execution remain required gates. The prior tiny executable cannot certify this generic executable or the full 3000-row case.

## Protocol and numerical checks

The bit-cut phase of source to destination is determined by the least-significant differing owner bit and its source orientation. Each phase has exclusively sending, receiving or idle endpoints. All PEs initialize MP before the initial collective, reuse buffers only after completion, and enter each collective after local phase traffic completes.

Halo intervals are contiguous in ownership-permuted column order, with one interval per source owner. The first tag is range-checked before binary-search source inference. The terminal interval sentinel is never used as an owner index. The entire expected one-to-three-entry interval, epoch tags, exact slot sequence, duplicate state and poisoned tail are validated before any payload or bitmap commit. Physical receive completions advance even on invalid data, so acceptance failures do not skip the remaining expected receives.

Startup validation checks active sizes before variable-length access, CSR ends, packed padding, finite input/coefficient representations, strictly ordered sender entries, phase membership, unique ordered receive owners, interval lengths, complete halo coverage and exact per-phase receive counts. Arithmetic uses separate synchronous FP32 FMULS and FADDS on two lanes. Original CSR order is retained; split accumulation has its separately declared reference.

The constrained P<=1000 and explicit capacity bounds keep narrowed array indices and P*F within i16 range. Generic non-power-of-two arithmetic is supported by the phase formula but is not exercised by this 64-owner run. No unrestricted malformed-header memory-safety claim is made: the installed MP API supplies no receive capacity argument.

Root and an independent reviewer read the source; no concrete source blocker was reported before compilation. This note records source review and a prospective array ledger, not execution PASS. The source author performed no SSH, compiler or simulator operation.
