# Fixed real-row replay source gate

The new device sources are complete and frozen for parent review. No old source was modified. No compiler, SSH, SDK or source-fixture computation was performed by this source task.

| File | SHA-256 |
|---|---|
| `pe_row_tree.csl` | `79189bdfdae8c55f243f345661e8ff068523c1d0a9890f84629b04e402764eaa` |
| `layout_halo.csl` | `6790e34bf7de68f667c6262512ee5cf65c374b30162afd7a45f56a5bb9d106ec` |

## Frozen ABI

Fixed width2/height2; owner=`x+2*y`. `fmain` is the only exported entrypoint. Exactly two calls are admitted, epoch1 then epoch2. All input/output symbols use u32 host staging, including every FP32 bit pattern.

- `row_config[4]`: epoch, original row ID, active count, minimal power-of-two tree width.
- Immutable inputs `coefficient_bits[512]` and `q_bits[512]`.
- Outputs `products[512]`, `tree_nodes[1023]`, `prefix[513]`.
- `status[12]`: completion, epoch, owner, row ID, active count, width, multiplication steps, tree additions, sequential additions, root index, errors, cumulative calls.
- Good status: `[1,e,owner,row,n,w,512,w-1,512,2*w-2,0,e]`.

The host poisons all four output arrays before each call and echoes inputs independently. The device resets every output word, including every unused tree node, to positive zero. A malformed config returns completion2/error>0 without arithmetic; no collective or receiver can be stranded. Inputs are never overwritten. The host, not the device, authenticates the four-row selection and original source values.

## Arithmetic and bounds

Every multiplication uses synchronous one-element memory DSD `@fmuls`, following the already compiled two-element instruction form in `halo_transport_prototype_20260909/paired_spmv_v1/device/pe_halo.csl`. Every addition uses a separate synchronous `@fadds`. Results cross a stored FP32 boundary before reuse, and there is no FMA expression or asynchronous arithmetic callback.

All512 products are executed, including explicit positive-zero padded inputs. Active count must be1..512 and width must be its exact next power of two. Tree leaves occupy0..w-1. Each next level is written immediately after the preceding level; the final root index is2w-2 and is at most1022. Unused nodes remain positive zero. The sequential control exports prefix0=+0 and all512 additions, including padded-zero steps. It is not assumed equal to the SciPy CSR accumulation.

The input validator rejects nonfinite coefficient/input bit patterns and nonzero padding. Any generated nonfinite product/add result records an error while retaining its actual bits and completing the bounded loops. No numerical repair is attempted.

## Resources and memory

The only imported PE module is the qualified installed `<memcpy/memcpy>`. This source allocates no application fabric color, queue, local task, explicit DSR, message-passing library, collective, native SpMV or timestamp. Arithmetic DSDs/register allocation and memcpy coexistence remain compilation gates.

Declared exported arrays total12,352bytes per PE; three one-element arithmetic arrays add12bytes. Two u32 state scalars add8bytes. Pointer storage, descriptors, compiler temporaries, alignment, imported code/static data and stack are additional. This diagnostic stores every tree level; its1023-node array is4092bytes. The2048byte minimum one-row working-scratch estimate in the numerical plan is not this diagnostic's full allocation and is not a native-kernel coallocation guarantee. Actual ELF static evidence must be checked before runtime.

## Local tests and remaining gate

`review/device-source-v1/evidence-v1/result.json` records six passing source-contract/index tests. Every active count1..512 was checked with an independent symbolic level-major construction: each child is initialized before use, each active node is written exactly once, the root contains all width leaves in order, and no index exceeds1022. Tests also cover exact ABI exports, reset/epoch rules, narrow casts after validation, immutable inputs, explicit synchronous arithmetic and absence of new fabric/timing resources. These are source/model tests, not a CSL execution claim.

Measured test wall0.0624273seconds, CPU0.078125seconds. Independent floating-point fixture tests, fake driver/transport gates, parent review, actual compilation and all-word device readback remain separate prerequisites. A successful run would qualify only these four fixed complete-row arithmetic replays, not fullHq, native2D association, global stopping, a solver, chemical accuracy or performance.
