# SDK-derived native hypersparse SpMV: source and input qualification plan

## Decision

Proceed with offline input qualification for the exact 3,000-row water matrix on the SDK's native 40-by-25 matrix layout. Preserve the reviewed WSE-3 derivative unchanged. Its numerical execution is still unqualified. The next remote gate, if separately approved, is correctness and resource inspection; no timing comparison is ready.

The two input vectors must be the **same pair used by `water_spmv_v1`**. They are distinct vectors, rather than two copies of one vector. This gate computes two scalar products sequentially because the SDK kernel is single-RHS. It does not run QEq or PCG.

This note follows `overnight_research_20260910/BASELINE_DECISION.md`. The executable read-only scaffold is `inspect_sources.py`. Its fresh output, `inventory-v1/inventory.json`, has SHA-256 `ce348a09fa92d64e6c46ebac96f3127a5e59e1c2b3552b02a497c1771349ab1d`. It authenticates source files, binds the existing water inputs, and independently counts every SDK matrix block. It does not call preprocessing, generate the large fixture, or import an SDK runtime.

## Source identity and current evidence

Official source is [Cerebras sdk-examples, commit 06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1](https://github.com/Cerebras/sdk-examples/tree/06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1/benchmarks/spmv-hypersparse), preserved under `profiling_20260905/sdk_spmv_baseline_v1/vendor-v1`. Its complete 11-file inventory, including Apache-2.0 license, was authenticated against manifest SHA-256 `e52dd46cb606a59d471d23666c385f5125ad37cb47b8f63985ceef8c8d7dd8a3`.

Selected derivative source root:

`profiling_20260905/sdk_spmv_baseline_v1/stage_c_v2/package-v1/source`

Every selected file is byte-identical to the source preserved by the successful compiler-only diagnostic at `stage_c_v2/compiler_diagnostic_v1/evidence/source`. The port ledger SHA-256 is `c45793f61001b7aa357b6f4ed8064350754b39cf46dad061a0a86d7ae6ec22ff`. Complete official and derivative hashes are in `inventory.json`.

| File below `benchmarks/spmv-hypersparse/` | Selected SHA-256 | Role |
|---|---|---|
| `src/layout.csl` | `643635ed9466da29d8678c4c0190bd58b4a026f49feae557eb9f7f312c99ed50` | Native rectangle, parameters and exports; derived |
| `src/kernel.csl` | `4b5806efb1143b1e1f1690fc49059b3bfd31b1df6ac4eff643b53223fc5cdc99` | Native arrays, scalar entrypoint and callback; derived |
| `src/hypersparse_spmv/pe.csl` | `1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472` | Vertical input streams and horizontal output reduction; derived |
| `src/hypersparse_spmv/layout.csl` | `b3f53a98479e28ef8a256e9fc6e6b793b174aa7e3905501726ca5353a06599df` | Native routes; unchanged |
| `preprocess.py` | `2fe9790a94bbb9e710ee29fb65cc426779de474efe6d7f40b98fa6cc60b4ca79` | Official host-only sparse packing; unchanged |
| `run.py` | `f6bf64564754e364c400d207c53235d9baeef5a1603aa08a3d77a8380a194e82` | Extract four authenticated pure layout helpers only; never execute this driver |

The derivative contains the documented bounds-safe reverse cursor, WSE-3 queue/microthread port, removal of conflicting synchronization resources, fixed directional output queues, and reset-completion guard. Three of the eleven files differ from official source. The `allreduce2R1E` sources remain in custody, but the selected wrapper/layout no longer instantiate the removed synchronization module. Describe this baseline as **SDK-derived hypersparse SpMV**, never as untouched or stock-equivalent SDK code.

The old 15-by-7 compiler diagnostic completed in 8.26 seconds after omitting `--out-routes`; it executed zero SDK runtime calls. Its 20 stored compute images covered 105 destination tokens under an inferred placement decoding. Text ranged from 13,160 to 13,328 bytes, and the maximum allocated low-address endpoint was 16,496 bytes. These old observations neither prove new 40-by-25 fit nor runtime correctness. Shared ELF images mean file count cannot stand in for PE coverage.

## Exact operator, native ownership and ABI

Source CSR SHA-256: `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`, from `water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz`. Retain all 1,259,866 stored coordinates. Cast coefficients once from the authenticated FP64 source to FP32; no rescaling, dropping, random replacement, or second reconstruction. Maximum coefficient rounding change is `8.148193373358481e-7`; this is an operator-quantization fact, not a charge-accuracy result.

For PE coordinates `(x,y)` and local lane `l=0,1,2`:

| Component | Native mapping |
|---|---|
| Matrix rows | `120*y .. 120*y+119` |
| Matrix columns | `75*x .. 75*x+74` |
| Input vector entry | `g=75*x+3*y+l` |
| Output vector entry | `g=120*y+3*x+l` |
| Our identity row-owner entry | `g=120*y+3*x+l` |

The output layout already equals our identity row ownership. Input redistribution changes owner for 2,988 values per RHS, or 5,976 for the pair. This counts logical values only. It does not estimate network words, hops, cycles or an implemented redistribution.

Reuse the exact frozen vector bits from `water_spmv_v1/host/evidence-v1/arrays.npz`, SHA-256 `33b104fa435d8c75d1be2eefd0adda7bb722a86aab8e8a5d5139fa990c5c39a9`, and verify their formulas independently: `s[g]=FP32(1+g/256)` and `t[g]=FP32((-1)^g*(2+((37*g)%257)/128))`. Their raw 3,000-word SHA-256 values are respectively `59bf70a12ec108e508d459d9004c6be1170fc1a319e57101a2db7497bde6803e` and `a5a3bd863c0d19a5e6369ce09b23efdf7bb4208392946724ad9086dc6fb50a55`.

The native ABI uses these per-PE extents. Matrix and vector host tensors are `[height,width,extent]`; wire order is `ravel(order='F')`, with **height fastest**. Output decoding reverses this exact order before applying the native ownership formula.

| Export | Extent | Native storage / host staging |
|---|---:|---|
| `mat_vals_buf` | 2213 | FP32 / FP32, 32-bit transfer |
| `mat_rows_buf` | 2213 | u16 / u32, 16-bit transfer |
| `mat_col_loc_buf`, `mat_col_len_buf`, `mat_col_idx_buf` | 75 each | u16 / u32, 16-bit transfer |
| `y_rows_init_buf` | 120 | u16 / u32, 16-bit transfer |
| `local_nnz`, `local_nnz_cols`, `local_nnz_rows` | 1 each | u16 / u32, 16-bit transfer |
| `x_tx_buf`, `y_local_buf` | 3 each | FP32 / FP32, 32-bit transfer |

This ABI does **not** use our custom packed-two-u16-per-u32 format. Each SDK u16 occupies the low 16 bits of a host u32 staging word. H2D upper bits must be zero; D2H raw upper bits are retained as evidence and ignored only when validating native u16 values.

All 1,000 blocks are nonempty. Actual block maxima are 2,213 entries, 75 nonempty columns, and 120 nonempty rows; the maximum terms from any one block into one matrix row is 44. Keep the conservative geometry-based numerical bound below rather than selecting a new bound after device outputs.

The official array formula gives `6*2213+6*75+20*3+26*120+4*3 = 16,920` bytes/PE. It omits at least the three u16 counts, alignment, descriptors, scalar/control/library state, task tables, stack and code. Matrix-plus-counts native data alone is 13,974 bytes/PE; host u32 staging for all nine matrix arrays is 19,096,000 bytes for the rectangle. Neither count is a compiled fit certificate.

## Prospective offline qualification

1. Load only the six named pure official host functions through the authenticated AST extraction already used by `upstream.py`. Do not import/execute official `run.py`, whose default path randomizes matrix values and generates its own vectors. Use the exact source CSR and its sorted CSC; preserve coefficient bits through CSR-to-CSC conversion.
2. Call unchanged official `preprocess` on copies of the sparse arrays. No dense matrix or ELL detour is needed. Independently decode every active matrix entry through column offsets, relative row positions and `y_rows_init_buf`; compare sorted coordinates and all FP32 coefficient bits against the source cast. Check count maxima, zero padding, strict column/row order, complete coverage and no duplicates. Check that preprocessing did not modify its inputs.
3. Independently enumerate input/output ownership. Verify official pack/unpack functions against that enumeration, exact cover, both vector bit patterns and wire round trips. Malformed dimensions, altered values, high u16 staging bits, corrupted offsets, missing entries and a swapped x/y mapping must fail focused tests.
4. Derive a sparse exact-dyadic reference for both products. For each row and RHS use `S=sum(abs(H32[i,j]*x32[j]))` and exact `z=sum(H32[i,j]*x32[j])`. Freeze `u=2^-24`, `gamma117=117*u/(1-117*u)` and accept only `abs(exact(captured_FP32)-z) <= gamma117*S`. If storing FP64 references/bounds, account for exact reference rounding and round the bound outward. Use scaled absolute error, not relative error to a cancellation-small output.
5. The depth 117 follows the inspected source: one separate product; at most 75 local additions into a north/south accumulator; one N/S merge; at most 40 additions of block partials into the final output. Fused multiply-add has no greater rounding count. Horizontal forwarding itself copies values. This argument assumes each coordinate is consumed once and target arithmetic follows the stated FP32 model; numerical acceptance does not prove source scheduling safety.
6. Before device execution, certify finite normal-or-zero inputs, a nonzero exact-product grid at least `2^-126` (preventing subnormal intermediate results under any supported ordering), and `S/(1-117*u)` below maximum finite FP32. Freeze this gate before observing any output. Require finite captured values and independently inspect arithmetic lowering if it contradicts the modeled semantics.
7. Save a new binary bundle and manifest, source/hash inventory, numerical contract and host test evidence under a fresh `evidence-v1`. Keep full FP64 source local; bundle only known native matrix/vector inputs and qualification references. No expected output is uploaded as a result.

## Prospective compiler/runtime gate and budget

The fresh driver should retain the old blocking, simulator-only lifecycle and replace its hard-coded 15-by-7 extents with authenticated 40-by-25 extents. No hardware endpoint. One compile, then one simulator session if compile/resource gates pass. Proposed parameters are `nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=2213,max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=120`; preserve the reviewed channels/memcpy options and omit `--out-routes`. Fabric margins/offsets must be derived from the same compiler contract, not copied from the old 22-by-9 fabric.

Use the current root-qualified bounded simulator configuration and trace suppression. The source-internal timestamps require `f_enable_tsc`; they are not read in this correctness gate. Do not invoke timing entrypoints. Upload the matrix once, verify a complete matrix echo, initialize output to a finite sentinel once, then execute `s,t,s,t` without clearing outputs between calls. This checks changed inputs and repeated use of the native reset path. Preserve raw output and input echoes after every call, and final matrix echo. Validate every captured result immediately; any failure stops later calls. Repeat bit equality is diagnostic because legal interleavings can change arithmetic ordering; each repeat must independently satisfy the frozen numerical bound. Every D2H host buffer starts poisoned, incomplete captures are preserved, and cleanup makes one final stop attempt even on failure.

Suggested scheduling allowances, not measured performance: 2–5 minutes for full official preprocessing plus independent sparse decoding/reference generation, with a 10-minute offline cap; raw persistent fixture around 20–25 MB before compression, with construction temporaries budgeted at 512 MB. Official preprocessing performs Python loops and a per-entry row-list search, so record actual host time separately. The existing custom full-water oracle took about 54 seconds locally; native packing has not been timed. For a future remote gate, propose a 300-second compiler cap and a separate 300-second total runtime cap, one attempt each; root must confirm these against VM resources and the remaining overnight deadline. The old 8.26-second small compile is only a planning anchor. A timeout is a qualification failure, not evidence of slow device cycles.

Inspect all generated compute placements, shared-image coverage, allocated sections, code/data layout and available runtime stack information before numerical execution. Report dynamic stack uncertainty explicitly. Do not require one ELF filename per PE or reuse the old source's static endpoint as a new limit.

## Comparison boundary

Passing this gate establishes native SDK-derived SpMV correctness for one authenticated FP32 matrix and the tested pair/repeats. It establishes no full-solver performance, chemistry benefit, stock equivalence, or novel sparse algorithm.

Our current diagnostic traverses the paired product twice: local/remote accumulation plus a second full-CSR product. Its twenty phase collectives and qualification bookkeeping are also real work. SDK executes one product per scalar call. Before comparing cycles, qualify a production path or account for matched work. Native-input SDK timing and solver-ready timing must remain separate; the latter must include resident ownership conversion. Sequential scalar calls versus paired payloads also confound a claim about selective communication, so a paired SDK-derived control or custom single-RHS ablation is required for that attribution.

No remote action or large baseline fixture generation was performed for this inventory. The next decision is approval of the above offline bundle construction, followed by independent review.
