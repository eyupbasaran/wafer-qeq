# Isolated vector-fill source preview

Parent: the qualified scalar-profile candidate `f8b1676b…2caa76`, complete
40x25 geometry with N=3000, one ordinary forward-naive product. This preview
authenticates all 1004 source files and changes only `kernel.csl` at two exact
anchors: add one contiguous N-word memory DSD for the existing `global_q`, and
replace the full scalar zero loop with a synchronous DSR load and `@fmovs` of
FP32 positive zero. There is no new data array, runtime control or candidate.

## SDK precedent and lifetime

The retained official SDK2.10 WSE3 stencil implementation explicitly uses
`@load_to_dsr(dest_dsr_send, mem_y_z_buf_dsd);` followed by
`@fmovs(dest_dsr_send, @as(f32,0));` to reset a vector, before activating its
communication task. Source: `sdk-examples-v2.10.0/benchmarks/benchmark-libs/`
`stencil_3d_7pts/wse3/pe.csl`, lines312–318, SHA70254202…a5ea0879,
[upstream commit](https://github.com/Cerebras/sdk-examples/blob/4866cf330333446cb5e529e10f36be4600d1df29/benchmarks/benchmark-libs/stencil_3d_7pts/wse3/pe.csl).
The local primary-source bytes, rather than a guessed instruction API, are pinned.

The new instruction has no async, activation or fabric operand. It executes
after the completed READY collective, which uses DSR1, and before owned-word
insertion or activation of any exact-gather task. It reuses the existing DSR2
destination. Every subsequent gather send reloads that destination before its
asynchronous move. Existing row arithmetic also reloads its DSRs after the
gather retires. No new task, color, queue, DSR reservation or phase is introduced.
Native compiler lowering and lifetime behavior still require qualification.

All 3000 locations become positive-zero bits before the unchanged three owned
words are inserted. Existing insertion still canonicalizes either signed zero
to positive zero; all other admitted normal finite input words are unchanged.
The exact-gather engine, validation loops, CSR ordering, scalar arithmetic,
status/error guards, timestamps and exported ABI are byte-identical. Profile
slots2→3 still include both zero fill and owned insertion. Reversing exactly the
two edits must reconstruct the full parent kernel byte for byte.

## Why isolate this change

The authenticated all-PE archive from the scalar-profile run contains1000
same-PE adjacent-duration sequences. Fill plus insertion has median90,144
cycles, or median20.18% of each PE's complete local profiled interval. Arithmetic
has median26.29% (maximum27.34%). These are observed instrumented diagnostic
fractions, not cross-PE aligned critical-path attribution or potential speedup.
No instructions-per-cycle or native vector-fill time is inferred. The profile
used saved q55 as an operator input, not the first native search direction or a
completed solver trajectory; its numerical checkpoint screen did not pass.

The existing 20% whole-operation decision threshold is unchanged. This preview
does not redefine that threshold using the narrower READY-to-DONE interval.
The slowest observed local profiled span is446,757 cycles at(0,0); its fill plus
insertion phase is90,054 cycles (20.16%). A nonzero-cost replacement of fill alone
therefore has very limited room against that target. Later measurements must
report the same complete local span, all subphases, and the unchanged root
READY-to-DONE interval separately. No target is satisfied by this source preview.

The archived `csr_startup_validation_source_v1` proposal is separate. It moves
immutable CSR checks to paid cold startup and intentionally changes subsequent
corruption-detection coverage. This fill change retains every per-H validation
check and changes no corruption policy. CSR validation is outside READY-to-DONE;
fill is inside. Do not combine interventions or compare their local intervals
as if they measured identical work.

## Qualification boundary

Tests cover source identity/reversal, all1000 owner spans, N=3000 tails, stale
poison/NaN/signed-zero contents, both-zero canonicalization, synchronous ordering,
unchanged timing guards and the full all-PE clock archive. They are toy memory
semantics and source checks, not a CSL/DSR emulator. There is no product, solver,
compiler or simulator execution. A future test must verify fit and all3000
native output words against the unchanged forward-naive reference, with the
same checks, clocks, receipt/ACK custody and numerical reporting. Descriptor,
alignment and code size remain unknown. No speedup or novelty claim is made.
