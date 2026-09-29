# Official hypersparse SpMV baseline: stage-A contract

Stage A qualifies a local input adapter for an official general sparse-matrix kernel. It produces no SDK execution, compilation, new PCG solve, device timing or performance comparison. The current result is source custody plus host representation qualification. Future execution remains blocked on the device and numerical gates below.

## Question and fixed scope

The proposed comparison asks how the official two-dimensional hypersparse SpMV representation handles the exact operator and search vectors used by the existing QEq solver. It is a kernel/component baseline. It cannot establish end-to-end QEq superiority, new chemistry, a general SpMV advantage, or publishable novelty by itself. The seven-point stencil example is a structured-stencil reference and is outside this generic matrix baseline.

- Start with N=105 and a 15-by-7 compute rectangle, matching the existing R1 physical PE count and geometry. There is no matrix permutation, geometry search, new matrix, new timestep or zero-elimination ablation in this stage.
- Use the authenticated frame-zero FP32 diagonal, active ELL columns/values, original RHS and recorded search vectors. Preserve the existing matrix and chemistry settings. The selected vectors are p at zero-based trace events **0, 22 and 45**, corresponding to solver iterations **1, 23 and 46**. Root fixture validation binds event semantics to the complete recorded masks and dynamic statistics.
- Each event has two RHS columns in their original order. The first two masks are 3; the final mask is 2. At event 45 the first search-vector column and recorded product are positive zero. Retain this real inactive-column case; do not drop it from a two-column work comparison.
- These cases were chosen from fixed trace positions before measuring the SDK kernel. They are three states of one matrix and one solve, not three independent chemical systems.

## Official source identity and loading

The upstream reference `rel-sdk-2.10.0` is a **branch**, not a tag. Public `git ls-remote` on 2026-09-06 resolved `refs/heads/rel-sdk-2.10.0` to **06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1**. The local repository HEAD and upstream `v2.10.0` tag resolve to **4866cf330333446cb5e529e10f36be4600d1df29**. The ten selected benchmark source blobs are identical between these two commits, but the recorded baseline identity is the exact branch commit, not an assertion that the commits are equal.

[Pinned official benchmark](https://github.com/Cerebras/sdk-examples/tree/06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1/benchmarks/spmv-hypersparse) is preserved under `vendor-v1`, with its Apache-2.0 LICENSE. The eleven-file `vendor-v1/SOURCE_MANIFEST.json` records exact byte lengths, SHA-256, Git blob IDs and commit-addressed public URLs. Its SHA-256 is:

`e52dd46cb606a59d471d23666c385f5125ad37cb47b8f63985ceef8c8d7dd8a3`

Key source SHA-256 values:

| Source | SHA-256 |
|---|---|
| `preprocess.py` | `2fe9790a94bbb9e710ee29fb65cc426779de474efe6d7f40b98fa6cc60b4ca79` |
| `run.py` | `f6bf64564754e364c400d207c53235d9baeef5a1603aa08a3d77a8380a194e82` |
| `memory_usage.py` | `e2f74f17bff7891303148a16f8d78a23ec4bb54bf144fa41284e76903e75932d` |
| `src/hypersparse_spmv/pe.csl` | `f9a78343009e8056303fd05fde65002b7400b69408b17d1959c87fde0d9f7491` |
| `src/kernel.csl` | `17edad4a7d58580969e3931db918e334fe60336704aa695d326667486a869503` |
| `src/layout.csl` | `6f8fcb7368fe1e512c5bdf10a226db472e49ed3009811d4b54bac79d477530c9` |

`fetch_upstream.py` downloads only that fixed public file list into a fresh directory. It never uploads local data, retries a failed request, cleans partial output, imports the SDK or executes downloaded code. Existing repositories and prior evidence are untouched.

`upstream.load_upstream(vendor_root)` first authenticates the pinned manifest, exact file inventory and every source. It then AST-extracts only six named host functions: `preprocess`, `memory_per_pe`, `dist_x_to_hwl`, `unpad_3d_to_1d`, `hwl_to_oned_colmajor`, and `oned_to_hwl_colmajor`. It supplies NumPy and math to these definitions. It never imports `run.py` or executes its module-level imports, random input generation, compiler, runtime, result printing or cleanup.

## Exact sparse representation

The primary adapter retains **4,253 structural entries**, comprising 105 diagonal entries and 4,148 active union ELL slots. Frame zero has **4,239 mathematically nonzero entries** and **14 explicitly stored zero off-diagonal entries**. Count both quantities separately.

- Reconstruct coordinate/value tuples from the separate diagonal and only the valid ELL prefix of each row. Ignore ELL padding. Reject duplicate coordinates, diagonal duplication, out-of-range indices, non-finite values and malformed lengths before calling the upstream helper.
- Preserve every source FP32 value bit, including positive and negative zero. Do not construct sparse data by scanning only nonzero values of a dense matrix. Do not call `eliminate_zeros`, generate random weights, merge duplicate coordinates or silently change precision.
- Produce sorted, duplicate-free CSR and CSC with identical coordinates and value bits. The official preprocessing algorithm requires sorted CSC row indices; its own small set of assertions does not establish full CSR/CSC consistency.
- Independently decode the official compressed local-row/column buffers and recover all original tuples bitwise. Validate local counts, prefix offsets, column lengths, compressed row indices and their bounds, rather than accepting host SpMV numerical agreement as proof of representation identity.
- The adapter can test its own robustness with synthetic in-memory malformed or signed-zero inputs. Those unit fixtures are not added to the proposed scientific benchmark cohort.

For N=105, W=15, H=7, the official matrix block at PE(px,py) contains global rows `15*py .. 15*py+14` and columns `7*px .. 7*px+6`. There is no duplicated matrix entry. This is a 2D block distribution, whereas current R1 owns an entire Hessian row per PE. The same compute rectangle therefore does not imply the same matrix ownership.

## Vector ownership and wire ABI

The official native input owns vector element `7*px+py` at PE(px,py), and its native output owns element `15*py+px`. Both local vector lengths are one and no vector padding is required for this shape. The existing R1 solver owns element `15*py+px`. Consequently, native SDK output matches current R1 ownership; native SDK input does not. Simply swapping same-sized input/output buffers does not establish correct repeated PCG use.

The host adapter preserves both RHS columns as a logical `(7,15,1,2)`-equivalent mapping with separate per-RHS transfer buffers. It must use and independently verify the official `COL_MAJOR` traversal (local index, x, y), not confuse it with canonical row-major PE ordering. Integer metadata uses uint16 values staged in uint32 host words for a future MEMCPY_16BIT transfer. The host checks prove byte layout and round trips; they do not prove actual H2D/D2H runtime behavior.

## Proposed future timing boundaries

No timings are produced in stage A. A later separately qualified plan must keep the following measurements distinct:

1. **Native one-RHS SDK SpMV:** begin with the correct vector already in SDK native ownership and the matrix resident; end when the native output and callback are complete. Include the routine's initialization, output clearing, train communication, local arithmetic and partial-sum reduction. Do not remove its internal reset work from this interval.
2. **Native two-RHS component:** perform two complete one-RHS calls for the two fixed columns, report each and their complete pair. The official kernel is single-RHS. Two sequential calls are an SDK dual-column adaptation, not a new fused official kernel. Preserve and measure the final inactive column for a fixed two-column comparison; an active-only alternative needs a separate matched work definition.
3. **PCG-ready two-RHS component:** begin with both search vectors in current R1 ownership and end with both products in that ownership. Include any required on-device redistribution to the SDK input layout, both calls and their scheduling/reset costs. Repacking on the host outside the native timer cannot be credited as a free solver integration. This path is currently unimplemented and unmeasured.

Matrix preprocessing, compilation and input transfer are setup costs, reported separately with an explicit reuse assumption. Comparing repeated operations over changing operators requires a later matrix-update cost policy. No cycle-to-time conversion based on the stock script's assumed 850 MHz, simulator wall-clock throughput, or stock bandwidth estimate is used as device evidence.

Future timing analysis must reconstruct each U48 clock from Python integers, bind the actual synchronization reference and propagation adjustment, preserve per-PE clocks, and distinguish rectangle makespan from per-PE durations. The stock `make_u48` is not adopted as a validated decoder. The local host `preprocess` wall time is not kernel timing. Boundary instrumentation and the current-solver comparator must be matched before any speedup claim.

## Source audit findings and future execution blockers

1. **Stock driver changes the scientific input by default.** In `run.py` lines 500 onward, lack of `--is_weight_one` replaces matrix values with random numbers. That misleadingly named flag merely preserves the supplied values. The new adapter bypasses this path entirely. The stock script also generates its own vector, so it cannot represent the recorded p cases without an explicit reviewed driver.
2. **Stock numerical failure only prints.** `verify_result` prints PASS or FAIL and does not raise on a failed comparison. A future driver must fail closed on independently prescribed checks. Stock `allclose` tolerances and its printed status are not this benchmark's qualification gate.
3. **Unsigned reverse-index source hazard requires qualification.** In `hypersparse_spmv/pe.csl` lines 613-615, `i` is `u16`, the loop guard tests `i >= 0`, and the continuation decrements `i`. Initialization at line 1788 sets `north_train_start_idx = local_nnz_cols[0] - 1`. This raises a source-level underflow/out-of-bounds concern for an empty block or a traversal exhausting index zero. Actual compiler lowering and runtime behavior have not been observed here; this is not a demonstrated SDK runtime defect. The selected matrix has **five empty blocks**, and twelve nonempty blocks have minimum local column greater than their physical y coordinate, so the concern is relevant to this fixture. Do not patch the preserved vendor or proceed to performance timing without an explicit resolution and targeted qualification plan.
4. **Repeat-call reset is implemented but unverified on device.** Each `spmv()` resets its pointers, coordinates and iteration counter, activates `init_task`, clears output/partial values and flags, and runs switch-reset code in completion paths. This is evidence of intended repeated-call support, not proof that all state is safe across arbitrary calls. A future correctness sequence must include changed inputs, repetition and the real inactive zero column, with bounded timeouts and no within-run recovery that hides a failure.
5. **Array-only memory fit is insufficient.** On the actual retained-slot fixture, official preprocessing reports maxima of 105 local entries, seven local columns and 15 local rows. Its memory estimator gives **1,086 bytes/PE** for one input/output element. Formula: `6*max_nnz + 6*max_nzcols + 20*local_in + 26*max_nzrows + 4*local_out`. This omits compiled code, stack, descriptors, counters, timestamps and other state. The stock `<46*1024` assertion cannot replace complete compiled ELF/address/stack/resource checks.
6. **Compile resources and numerical order remain open gates.** The source requires `prows >= 4`; its SpMV module uses six colors and fourteen local tasks, with a separate two-color synchronization helper and fixed queue/DSR assignments. Preserve these sources for the native control. Integration with PCG or added redistribution must reconcile resource collisions and target compatibility. The official column-based partial reductions change FP32 accumulation order relative to diagonal-first ELL; bitwise equality of device output with the current solver is not a sound default. Before runtime, freeze an order-aware forward-error gate against independent exact-FP32-input dot products, including cancellation and inactive-zero behavior. Existing host ordered-ELL parity and FP64 error summaries do not select or waive that gate.

## Stage-A acceptance and permitted conclusions

Accept stage A only when the fixed source inventory authenticates, the selected traces and masks authenticate, every structural entry and vector bit survives logical and wire round trips, and malformed-input tests fail closed. Record host versions and distinguish official preprocessing output from independent reconstruction checks. Preserve all sources and outputs in the new namespace.

Passing stage A supports: **the exact frozen QEq input can be represented by the official host preprocessing and vector layout functions at the selected geometry**. It does not support a correct compiled kernel, runtime safety, a measured SDK baseline, a faster solve, a chemistry advantage or a novelty claim. The unsigned-index concern, numerical gate, repeated-call/transfer checks, complete resource fit, and matched timing implementation remain explicit prerequisites for any later execution.
