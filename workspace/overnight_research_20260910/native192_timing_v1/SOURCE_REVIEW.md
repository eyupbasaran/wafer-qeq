# Native192 resident timing source gate

## Scope and identity

Only the enclosing native kernel/layout are changed. The original eleven-file source tree is preserved in a fresh namespace; nine files remain byte-identical, including the complete qualified numerical/transport module. Two exact common-allreduce files are added, for thirteen source files total. Complete sizes and SHA-256 values are in `review/source-tests-v1/result.json`.

- Changed `source/benchmarks/spmv-hypersparse/src/kernel.csl`: 15,040 bytes, SHA-256 `967891f73f775dbccbad4fb6a91c7be5d5e849de6bdaeb316000f9cb5f479d0b`.
- Changed `source/benchmarks/spmv-hypersparse/src/layout.csl`: 6,662 bytes, SHA-256 `79f4dc6776eff4f1f935f7b7423ee75c0518199661200551f9195379041966d8`.
- Unchanged native `hypersparse_spmv/pe.csl`: 80,411 bytes, SHA-256 `c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3`.
- Exact common-allreduce PE copy: `46594ffe75f5768b4cfb262e540d0a5c169afc5c0e809fa95366992f12ce7c35`; layout copy: `c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3`.

The enclosing kernel diff is three new parameters, the native callback parameter change, and one marked wrapper block. Removing these additions restores every nonblank original kernel line exactly. Existing numerical arrays and legacy symbols are retained. The timing driver must call **`start` only**; the retained legacy `f_spmv` symbol does not establish a supported independent untimed path after its callback is replaced.

## Device ABI

The native matrix and `x_tx_buf[3]`/`y_local_buf[3]` exports retain their existing types and semantics. New input is `run_config[2]u32 = [epoch, mode]`, with mode 0 wrapper-only and mode 1 one native scalar SpMV.

| New output | Extent/type | Expected successful content |
|---|---|---|
| `wrapper_status` | 12 u32 | `[1,epoch,2,0,is_root,is_root,1,1,1,mode,epoch,completed_epochs]` |
| `time_words` | 6 u32 | Root `(7,7)` only: three little-endian u16 chunks for each of t0/t1; other PEs all zero |
| `cumulative_errors` | 1 u32 | Zero; sticky saturating error count across epochs |
| `precheck_result` | 3 f32 | `[epoch,mode,0]` |
| `ready_result` | 3 f32 | `[64,64*epoch,0]` |
| `done_result` | 3 f32 | `[64,64*epoch,0]` |
| `body_status` | 4 u32 | `[1,mode,mode,mode]`: preparation/start/callback/mode |

Wrapper-only `y_local_buf` is exactly `-12345.25` on every lane. Numerical mode keeps the native input vector unchanged and receives the existing native result in the existing row-output distribution. The prescribed six epochs are modes `[0,1,1,1,1,0]` with numerical vectors `s,t,s,t` in the four interior calls. The exact host fixtures and arithmetic bounds remain a separate host gate.

## Causal timing and callback behavior

Sequence: PRECHECK MAX, READY SUM, timed outer preparation, either one native call or wrapper-only bypass, DONE SUM. No MP module, artificial INIT barrier, additional transport phase or transpose is introduced.

The reference hook records t0 after the READY gather and before its release broadcast. The READY completion callback poisons the output and calls the native function; all native pointer setup, `init_task` reset, arithmetic, routing, row-scratch copies and original internal timestamp reads are inside the interval. The native module's final callback increments its guarded completion record and enters DONE. The root records t1 after the DONE gather and before its acknowledgment broadcast. Host unblock occurs only after that broadcast, completion/epoch checks and status finalization.

The native callback rejects inactive, wrong-phase, not-started or duplicate invocations without issuing another collective. Such an unexpected event may fail by a bounded host timeout, rather than falsely completing an epoch. Errors saturate at 65,535 and cannot silently wrap to zero. PRECHECK detects local epoch/mode/configuration issues, and READY's common error sum makes numerical-body bypass unanimous. Every successful completed epoch updates the monotone sequence counter once. For the allowed epochs, `64*65535 < 2^24`, so integer collective contributions and totals remain exactly representable in f32.

The native module gates horizontal reduction on completed vertical resets and invokes its final callback only after its own two horizontal trains stop. Its `post_processing()` has no source state mutation after `f_callback()`. The common allreduce likewise invokes its completion callback last in its completed state. These source facts support sequential local DSR/microthread reuse. Actual compiler allocation and repeated-call behavior still require qualification.

## Resource and memory ledger

- Native: colors 1–6, input queues 4–7, output queues 2–5, local tasks 10–20 and 24–26.
- Common wrapper: color 7, input queue 3, output queue 6, local tasks **8, 9, 22, 23**, explicit destination/src0/src1 DSR ID 1.
- Memcpy/system: input/output queues 0–1, colors 20–23, local tasks 21 and 27–30; original system task usage is unchanged.
- No old `allreduce2R1E` module is newly imported; its preserved source files are inactive dependencies.
- DSR ID 1 and any corresponding local microthread overlap is sequential, between completed native work and completed wrapper collectives; no simultaneous coallocation is asserted.
- New declared wrapper arrays total **160 bytes per PE**, including the three-f32 work record and both three-u16 timestamp arrays. Additional scalar state, pointers, common-allreduce arrays/code, compiler spills and stack are not included in that array-only subtotal. The new build needs its own complete static ELF bounds check; prior native memory measurements are insufficient.

## Local verification and remaining gates

`review/source-tests-v1` contains **13 passing local tests**, zero failures/errors: original source closure, numerical-module byte identity, exact common-allreduce copies, enclosing-kernel reversal, exported extents, task/queue ledger, one active numerical callsite, root-only endpoints, declared array bytes, and abstract repeated-epoch/error/callback/causality models. These models are contract tests, not a CSL interpreter, liveness proof or device execution. No compiler, SDK, runtime, remote connection or scientific computation was run by this source gate.

The main agent still needs to review and freeze the host/runner, authenticate exact parameters and inputs, compile once in its fresh namespace, check all stored ELF bounds, and validate actual six-call timing/outputs. Native-input layout is explicitly preloaded: moving 168 input values from row ownership is excluded. No solver-ready ratio, full-water extrapolation, hardware performance or novelty claim follows from this stage.
