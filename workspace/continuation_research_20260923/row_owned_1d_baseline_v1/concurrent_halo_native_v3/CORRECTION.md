# Explicit independent receive microthread

The v3 runtime of the v2 source reported a simulator fatal at cycle 19266: `trying to term ut_instr[2], but it is not ours`. This is an observed failure, not an incomplete correctness pass. Its operation must be closed and retained independently.

The source had explicit TX microthread 2 but no receive microthread override. West reception uses input queue 2 and can overlap TX. The documented default assigns the first fabric operand's queue ID when no override exists, so both could select UT2. The additive correction assigns RX UT4 in each of four receive fabric-DSR loads and their four `mov32` operations; TX remains UT2. The explicit instruction option agrees with the descriptor option. See the [Cerebras microthread semantics](https://cerebras-sdk-docs-130.netlify.app/csl/language/microthreads_wse3).

Only these eight option structs and one constant are changed. All routes, four-buffer ownership, packet contents/extents, metadata, stage/callback logic, 1→2→1 sequence and ABI are preserved byte-for-byte after reversing the correction. Fifteen of sixteen source files are unchanged.

Resource census: overlapping send/receive streams use UT2/UT4 and separate DSR2/DSR3. Reduction uses input queue3/output queue6 (implicit UT3/UT6), with callback retirement before halo entry and halo retirement before DONE reduction. The retained SDK memcpy source uses queue0 for data and queue1 for commands; no UT4 override appears there. Host transfers remain outside the active entry and the command stream is released only after the DONE callback. This is a source/lifecycle check; the new compiler and native three-entry test are still required.

This correction does not establish a new performance result, full-size fit, or complete solver qualification. The same possible implicit-UT hazard in earlier dense exact-gather code must not be dismissed merely because that earlier run completed; it requires a separate source review, not silent edits here.
