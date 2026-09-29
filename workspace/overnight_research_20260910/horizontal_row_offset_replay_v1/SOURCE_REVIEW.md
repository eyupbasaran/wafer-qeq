# Offset-zero row-scratch source scope

The approved plan is implemented in `device/layout_halo.csl` and `device/pe_replay.csl`. No host or remote source was modified by this agent.

The prior source pins and allowed diff are checked by `review/test_source_contract.py`. Removing marked SCRATCH blocks recovers the prior replay after its two extent-control branches are mechanically fixed to their original-mode values and three comments are updated. The complete f32 `send_vals` body is byte-for-byte unchanged as text. Both receiver functions retain their original-mode operands, including 24-element memory destinations. Header transfers, receive containment, queues, routes, DSRs, UTs, local tasks, callbacks and four-coach schedule are unchanged.

Both source modes execute the same `prepare_row_scratch` after the selected original buffer is filled. It copies indices `offset .. offset+length-1` into `row_scratch[0:length]` using scalar u16 loads/stores, then leaves the remaining scratch entries as 65535. This fixed 24-u16 scratch introduces 48 declared bytes; its 96-u32 readback history introduces 384 declared bytes, before descriptor/pointer/code/alignment effects. No physical base alignment is asserted.

Every original source index and scratch index stays below 24 for the four frozen lengths and offsets. A single scratch buffer is safe for this source-only protocol: preparation for the next coach occurs only after the preceding value-transfer callback in the unchanged `finish_coach` path. It is never rewritten while its row send is active. The receiver does not use scratch.

Common scratch-history capture occurs at TX state0 before logging/sending that coach's header. It reads all 24 scratch values in both modes. This placement leaves all scratch-history words poisoned immediately after host `prepare` and before `start`; the first internal scratch prefix has already been prepared but is not yet exposed in history. The sink's entire scratch history remains `0xdeadbeef`.

Only `send_rows` tests mode: mode 1 loads a length-limited, offset-zero `row_scratch_dsd` into the same explicit source-1 DSR and issues the same asynchronous `@mov16` with the same callback and priority. Mode 0 enters the unchanged original buffer/offset branch. Both arms keep fabric-output extent 1. f32 value transfers retain their original source offsets. No even-offset arm or native SpMV change is included.

The new output is `scratch_history[96]` u32 per PE. All prior output meanings are unchanged. TX transition offsets continue to denote the semantic original subrange, even in the zero-offset scratch arm. Full raw output totals 728 words across two PEs; both configuration echoes add eight words, giving 736 captured words per arm.

The compiled binary's added code/data and copy latency can change reproduction in mode 0. A passing scratch arm supports an intervention only if the original-offset arm fails in that same fresh binary. Neither result alone identifies an alignment prohibition, a toolchain defect or a production fix. Compiler acceptance, static resource gates and actual protocol/content checks remain required.
