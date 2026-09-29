# Complete-row CSR with a replicated vector: a missing baseline

Read-only source assessment,23 September2026. No prototype, compilation, SDK session, scientific source case or network operation was performed for this assessment.

## Decision

A complete-row CSR baseline with one replicated3000-word vector is plausible on the current1000-PE40-by-25 rectangle. Current evidence does not establish that2-D partitioning is necessary to fit this matrix, nor that it beats a competent1-D implementation. A compiled all-owner memory check and an actual accuracy/timing comparison are still required. This is a standard baseline, not a new algorithm.

The parent agent's direct structural check of the frozen frame997 H32 matrix found390–448 nonzeros per row, mean419.89, and at most1310 nonzeros in the current random three-row owner groups. This assessment uses those supplied counts; it did not rerun the matrix scan. The frozen represented-matrix identity is762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421; the current permutation identity is0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182.

## Payload storage

For one vector and three complete rows per PE, the assumed representation needs:

| Component | Bytes at the largest owner |
| --- | ---: |
|1310 FP32 coefficients plus1310 u16 global column indices|7860|
|Replicated q[3000] FP32|12000|
|Four u32 CSR row pointers|16|
|Payload-only total|19876|

19876B is a lower bound on the **complete implementation using this assumed representation**, not a universal storage minimum and not a compiled fit result. It excludes code, constants, compiler temporaries, stack, alignment, memcpy/runtime state, collective descriptors, protocol/input/output/status storage, resident chi/B/q/r/p/other solver vectors and the required1024-byte reserve. The full linked static-end limit remains48128B. Every owner, not just a representative one, must pass the existing gate.

Three-row ownership gives12MB of vector replication across1000 PEs. This is acceptable only if the complete per-PE image fits; aggregate wafer capacity alone is insufficient. The conclusion also does not generalize to a denser matrix, a larger N, a smaller PE count, or many simultaneous vectors. Reusing the old two-RHS CHO program wholesale would introduce2N vector buffers, a full-sized exchange dummy and trace arrays that this one-vector baseline does not require.

## The existing SDK primitive supports the vector size

The SDK2.10 example declares `allreduce(n: i16, in_tensor: [*]f32, op)` at [allreduce/pe.csl:255](</C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl:255>). It stores the caller's pointer, converts n to a u16 wavelet count and programs the memory/fabric DSD lengths at lines534–556.3000 fits the positive signed16 API and is below the0x7fff special DSD length value. The current source derivative uses the same mechanism at [pe.csl:265](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260923/compensated_repeat_v1/source_tools/candidate-v1/source/third_party/cerebras_allreduce/pe.csl:265>) and line539.

This ADD allreduce operates in place on the caller's vector. Its declared state at SDK lines180–227 consists of a pointer, scalar fields and a ten-i16 state sequence; the DSDs point to the caller's buffer. There is no additional O(N) array inside this primitive. This source fact does not quantify its compiled code or runtime stack footprint. The primitive uses one routable color, one input/output queue pair and explicit DSRs; a local CSR kernel should start only after its completion callback releases those resources.

The direct implementation is:

1. Zero the3000-word gather buffer and insert the three owned vector words.
2. ADD-allreduce that buffer on all1000 PEs.
3. Compute the three complete local CSR rows using the replicated vector.
4. Retain row ownership for output and subsequent solver operations.

Every gathered lane contains one owner's value and zeros elsewhere. For normal finite values this avoids accumulation roundoff from combining multiple nonzero contributions. Signed-zero behavior still needs an explicit policy or bitwise test; ADD is not automatically an exact bit-copy protocol. Duplicate or missing ownership must also be ruled out. The resident input/output ownership matches the existing solver, avoiding the2-D operator's separate row-to-column redistribution.

## Communication is simple, but zero-heavy

The SDK source explicitly receives all other row vectors one by one at the right edge, then all other column vectors at the bottom edge, then broadcasts from the bottom-right root. See [the state sequence:265](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260923/compensated_repeat_v1/source_tools/candidate-v1/source/third_party/cerebras_allreduce/pe.csl:265>), [state dispatch:453](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260923/compensated_repeat_v1/source_tools/candidate-v1/source/third_party/cerebras_allreduce/pe.csl:453>), [receiver loop:631](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260923/compensated_repeat_v1/source_tools/candidate-v1/source/third_party/cerebras_allreduce/pe.csl:631>) and [column configuration:890](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260923/compensated_repeat_v1/source_tools/candidate-v1/source/third_party/cerebras_allreduce/pe.csl:890>). All columns execute the column reduction; only the bottom-right complete sum is subsequently broadcast globally.

For40-by-25 and a3000-word vector, the dependent bottleneck service counts are:

`(40−1)×3000 + (25−1)×3000 +3000 =192000 data-word slots`.

This is a source-derived nominal stream count, **not measured cycles or a predicted runtime**. It excludes routing latency, control/teardown traffic, task scheduling, vector instruction/memory throughput, clearing the buffer, CSR arithmetic and the solver's remaining work. It assumes each relevant stream can sustain a word per nominal slot. Mesh links operate concurrently, so aggregate word-hops would be a different quantity. Simulator wall time must not be substituted for device cycles.

Most words transmitted by this gather are zero. Therefore, even if this baseline loses, that would not prove2-D superiority over every1-D scheme. A competent exact allgather or another established gather implementation remains a relevant stronger control. The old CHO code already contains row/column exact-exchange machinery, though extending it to three owned lanes is a separate implementation that has not been qualified here.

## Arithmetic and accuracy

The historical CHO solver already implements the zero-fill/allreduce/local-row pattern at [fused_spmv and gather_x:308](</C:/Users/eyupa/Documents/Cerebras 2/wafer-qeq/experiments/006_cho105_sparse_wse/pe_m3_pcg_full_solve.csl:308>) and [gather_p:617](</C:/Users/eyupa/Documents/Cerebras 2/wafer-qeq/experiments/006_cho105_sparse_wse/pe_m3_pcg_full_solve.csl:617>). Its `sum += value * vector[column]` may have a different compiler lowering and accumulation association from current separately rounded products and distributed reductions. FMA versus separate multiply/add must be made explicit or tested. It is incorrect to assume bit identity from an unchanged mathematical SpMV.

A complete-row compensated control is also straightforward conceptually: each owner can apply canonical rowwise Kahan or Neumaier using small scalar compensation state. This eliminates the current serial intercolumn Hq carry and avoids merging collapsed distributed partial sums. It still requires native arithmetic qualification, measured full gather cost and unchanged numerical acceptance criteria. No speed or accuracy advantage follows solely from the source design.

## What has been tested

CHO105 has executed replicated-vector controls. The newer3000-row custom halo transport uses complete-row ownership but selective subscriptions; it is a different communication implementation. The inspected continuation records contained no executed3000-row CSR/replicated-vector control. The earlier [Sep11 feasibility note:75](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/native_checkpoint_v1/feasibility/FINDINGS.md:75>) explicitly listed this alternative while leaving full-water fit open.

The honest next question is whether a simple complete-row implementation fits and reaches the same accuracy on this exact matrix, with the complete gather charged. Until that comparison exists, memory necessity and performance superiority are unsupported reasons to select the2-D implementation.
