# Native192 compensated source gate

The inner source is frozen at SHA-256 `4d3ba3164948b6163d99fdbeb828ca000d3a8d7ecb4178d06e8541f8d0f4640f`. Eight read-only source/ABI regression groups pass in `source-gate-v2/result.json`. This is not compilation or simulator evidence.

The thirteen-file source closure matches the prior tree. Only the inner PE, enclosing kernel and enclosing layout differ; ten other files remain byte-identical. Removing twelve explicitly marked arithmetic/observer additions and restoring six arithmetic statements plus the original SpMV signature recovers every non-whitespace character of the complete qualified inner source. The old inner hash remains `c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3`.

The first helper draft incorrectly returned a runtime array. The [official array/pointer tutorial](https://cerebras-sdk-docs-140.netlify.app/csl/code-examples/tutorial-topic-01-arrays-and-pointers) requires pointers for runtime array arguments/results. The [function syntax documentation](https://cerebras-sdk-docs-140.netlify.app/csl/language/syntax) also leaves parameter passing by value/reference unspecified. The corrected helper mutates a pointer to a caller-owned two-element array, snapshots scalar inputs into explicit local variables before shared DSD storage changes, and uses sequential rounded-add calls. The old draft was reconstructed by reversing only that helper correction and its recorded SHA was verified as `9b62e7c4b738d7d6372d79623df116fa3c576c92091e87a1d7e412f499eab872`; it is preserved outside the packaged source tree as `inner_pe_draft_array_return.csl`. No compiler was invoked for either version.

## Arithmetic and ABI

`spmv(x,y,mode)` takes mode0 ordinary explicit FMUL/FADD or mode1 Neumaier. The enclosing timed preparation calls `reset_diagnostics()` once, including on wrapper-only epochs. Entry checks preparation and mode without skipping required native communication. Compensation resets to positive zero; all unused observer words reset to `0xdeadbeef`.

The pointer parameters are `arithmetic_status[12]`, field-major `directional_history[5*R]`, ordered `owner_arrivals[2*pcols*r]`, and field-major `owner_final_state[2*r]`, all u32 staging. Status fields are mode, reset_done, starts, north_products, south_products, merged_partials, owner_additions, **finalization-function calls**, local_direction, errors, complete, reserved. Thus status7 is **1**, not3, on successful numerical completion. Direction is0 for unset/no-op,1 north or2 south. Owner kinds are0 local,1 from east,2 from west; the low16 tag bits give the owner-local row.

Every product is rounded separately. Neumaier uses `t=RN(s+x)`, `e=RN(RN(s-t)+x)` or `RN(RN(x-t)+s)` according to finite magnitude order, and `c=RN(c+e)`. The local merge visits `[sN,cN,sS,cS]`, starting at two positive zeros, then rounds `s+c` to the unchanged single-value payload. Owner accumulation follows its recorded actual addition order; finalization occurs once after both horizontal trains complete, before timestamp/callback. Ordinary merge is one rounded `sN+sS`; ordinary owner finalization performs no additional add.

All observer writes are common to both modes. Directional snapshots precede native buffer reuse. Owner row/kind and capacity guards precede log stores; an overflow records an error while retaining physical progress. The ordered log is bounded by3 rows times8 source-column partials, with one partial per source column/row under the authenticated native distribution. The independent replay must establish that contribution multiset and may not infer global order from cross-PE logs.

## Resources and remaining gates

No new queue, route, task, microthread, asynchronous operation or explicit DSR allocation appears in the added blocks. Existing native, MP, memcpy and AllReduce bindings remain unchanged. Synchronous scalar helpers add three one-float arrays and memory DSDs; actual compiler DSR coallocation remains unqualified.

Declared component increments are204B correction arrays,12B scalar-DSD arrays,4B mode scalar,744B caller-owned observers and4B extra run-config word. The968B subtotal excludes pointer/descriptor representation, scalar locals and local two-float temporaries, instructions, linker alignment and stack/spills. It is not a compiled-fit result.

The complete enclosing kernel/layout diff was reviewed. Pointer names/extents match; mode consensus encodes work+2*arithmetic in the existing three-value PRECHECK; reset remains inside the timed preparation; native arithmetic errors and completion feed the wrapper's DONE error path. Legacy f_spmv is preserved with an ordinary-mode argument but remains outside the authorized host interface, which uses start only.

The first source-gate attempt had seven passing groups and one test-harness error: a deliberately missing scalar snapshot raised ValueError rather than the test's expected AssertionError. Only that exception expectation changed. Both failure and success receipts remain; no CSL changed for the rerun. Combined outer command time was0.57043s; recorded test-body CPU was0.0625s. A conservative2s preparation/test charge covers those two small single-thread stdlib test processes including imports/finalization, below the10s allocation.

Numerical-oracle, full driver, package, compiler/resource and actual simulator gates remain separate. No numerical source computation, SSH, compiler or simulator operation was performed by this source implementation/review.
