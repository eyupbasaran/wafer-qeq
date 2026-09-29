# Profiling source candidate and implementation refinements

Fresh source candidate pins:

| File | SHA-256 |
|---|---|
| device/pe_halo.csl | bbbf2550229ef4057b1ee2cabec3f0ad6de284516f69fe9da67899355f0e2c32 |
| device/layout_halo.csl | d1a0c3e7b0d7dc1dadc5269117ffc170a3554ab42af9114789070a84d3ee5214 |
| device/third_party/cerebras_allreduce/pe.csl | 46594ffe75f5768b4cfb262e540d0a5c169afc5c0e809fa95366992f12ce7c35 |
| device/third_party/cerebras_allreduce/layout.csl | c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3 |

All additions are delimited by matched PROFILE_BEGIN/PROFILE_END blocks.
Removing them recovers the control PE and layout **byte for byte**, with their
previously qualified SHA-256 values. Both dependency files are byte-identical.
No old version was edited. The algorithm and all original arithmetic/protocol
instructions remain intact. Added instructions can still change scheduling and
compiler allocation; this is a profiling derivative, not a performance fix.

The new ABI is exactly root_phase_time_words[45], arithmetic_time_words[12]
and profile_status[3], all u32. The last contains root-event mask,
arithmetic-event mask and a per-call saturated profile-only error count.
No profiling error changes execution or existing error counters.

The implementation retains the plan's root event indices0..14. Only INIT and
the12 transport hooks add timestamp reads. READY/DONE are copied from the
existing t0/t1 arrays after DONE completes; no extra samples are taken there.
Local and remote arithmetic each use two private snapshots, copied after their
end sample. Scratch and outputs reset before the original per-call clock enable.
There is no reset between any endpoints. The original time module and internal
implementation were read: *[3]u16 is the public pointer ABI, and the timestamp
read uses configuration-register reads rather than adding explicit DSRs/tasks.

Nine grouped source/abstract-clock tests passed in `tests-v2/result.json`.
They verify exact strip recovery, resource/mask/reset boundaries, six synthetic
calls, invalid/missing/duplicate events, no-op/stale-full-call residue, word/type
bounds, endpoint reuse and root arithmetic bracketing. Test source SHA:
`c50530508d3092e2b8101ecda19152f3914374396e2ef94e75fce26f346f29b2`.
The preserved first local test failed because a substring check for `mp.` also
matched `timestamp.`; only that test predicate was corrected. Device source
did not change between the two test runs.

### Host fixture refinement agreed with the parent

The plan proposed appending expected profile masks/zeros to a fresh fixture.
Implementation instead reuses the **exact unchanged scalar v3 fixture bytes**:
manifest70b5add760833a926174ea4c950798963b215205327a0454622c278c9a6c08a8,
arrays7013ffb77d0f877a6d74789c5f711d1af826d8884db32bb35581463310acc418.
The new driver derives expected profile masks/zero regions from the fixed mode
and root position using an explicit three-field PROFILE_SPEC. It validates these
separately after the unchanged numerical/protocol checks. No source matrix,
schedule, coefficient, vector, old array or fixture identity changes.

This adds18 D2H records and23,040 words to the six-call control:162 raw records,
171,008 words,192 operations and392 host-stage markers. The root's old clock
endpoints must equal new indices0/14. On the root's own clock only, local
arithmetic is bracketed by INIT and phase0, and remote arithmetic by phase10
and phase11. All PEs require local_start<local_end<remote_start<remote_end.
These checks introduce no cross-PE clock-alignment assumption.

The source-level array subtotal is3,154 bytes/PE,258 bytes above control:
240 new output bytes plus18 private scratch bytes. Pointer/scalar/DSD storage,
alignment, generated/imported code, spills and stack are excluded. Fresh compile,
runtime, all-output and independently audited timing gates remain required.

Independent architecture review found no concrete syntax/resource/liveness
blocker in the added fields/helpers/hooks and enclosing callback branches. The
installed time implementation reads three u16 configuration words sequentially;
the profile uses the same qualified SDK API and adds no independent atomicity
claim. The arithmetic intervals include call/return bookkeeping around the
timed loop region. They should be labeled instrumented arithmetic-region
durations, not the exact latency of only FMULS/FADDS instructions.
