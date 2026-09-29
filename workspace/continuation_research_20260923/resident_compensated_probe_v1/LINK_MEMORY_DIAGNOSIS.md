# Resident ABI4 link-memory diagnosis

The actual compile failed PE-memory linking after914.712seconds, exit1. It was not a timeout. Stderr reports insufficient memory for the task table and `.data.hi`, then a linker-worker termination complaint. The separate process record confirms known termination with no surviving descendants. Complete retrieval and exact ACK are retained under receipt `d161e7d86aa1c6834ae94a6b59db30ac700b0d40f09c06de679f4961d5538d1a`.

Evidence: `compile_control_v1/attempt-v1/retrieved/logs/compile.stderr` and `logs/compile.status.json`. No runtime was invoked.

## What the one retained compute image establishes

Only `build/bin/out_0_0.elf` and `out_rpc.json` remain in the returned build. Its complete nine-array initializer payload identifies authored owner0 exactly; all nine hashes match the frozen matrix manifest. This is a real compute image, not a stub. Failed link objects/maps and the other999 compute images were not retained. Therefore the exact overflow and largest functions on the failed PEs are unknown.

The comparison below reads ELF section/symbol tables, without executing either file. Reference image: `../compensated_spmv_compile_v1/attempt-v1/retrieved/build/bin/out_0_0.elf`, the successful standalone compensated operator on the same authored owner.

| Low-memory section | Standalone operator | Resident ABI4 | Change |
| --- | ---: | ---: | ---: |
| `.data.lo` |328|352|+24|
| `.text` |21,296|31,320|+10,024|
| `.data` |9,084|9,092|+8|
| `.bss` |5,728|6,084|+356|
| `.task_table` |1,024|1,024|0|
| Allocated low-memory end |37,472|47,872|+10,400|

Code accounts for approximately96% of this owner's total growth. The task table is unchanged in size; its linker error indicates that the combined layout no longer leaves sufficient room on failed PEs, not that the task table itself grew. `.data.hi` is zero bytes in the retained image, so its error cannot identify a large retained data object.

Owner0 leaves1,280bytes below48KiB, only256bytes more than the required1,024-byte reserve. This is not a full-grid fit result. The standalone operator's worst retained end is39,424bytes, but adding owner0's growth to that number would be an unverified extrapolation, not a measured resident overflow.

## Concrete large symbols and source locations

The resident owner0 `barrier_done` function is10,212bytes, versus3,172bytes in the standalone operator. Its source begins at `source_tools/candidate-v2/source/kernel.csl:435`; the added call at line437 dispatches the pilot state machine defined at line802. The latter has no separate emitted function symbol in this image and is incorporated into the large callback. This observation does not quantify each source statement's machine-code contribution.

Other large resident symbols are `pilot_launch_h`1,856bytes (kernel line756), `.teardown`1,660, `spmv_mod.compute_done`1,448 (native PE line804), `reduce_mod.f_state_entry`1,448, `spmv_mod.reduce_done`1,160 (native PE line935), and `spmv_mod.init_task`1,116 (native PE line1857). The unchanged native compute/reduction function sizes show that the growth in this retained image is concentrated in the added pilot/control path.

Largest data objects remain matrix values5,520bytes and row indices2,760bytes. North/south corrections are480bytes each; four directional value buffers are480bytes each; `q_column_bits` is300bytes. The pilot snapshot addition is36bytes at kernel line611. Removing snapshots alone would not address the observed10KB code increase and would weaken diagnostic coverage. The declared pilot storage increment is364bytes, consistent with the observed `.data` plus `.bss` increase; the extra `.data.lo`24bytes is separately observed descriptor/low-data overhead, not assigned to an individual object here.

## Already tested alternatives

These older tests used different resident source baselines and raw relocatable-object accounting. Their byte savings must not be transferred directly to this ABI4 image.

- `continuation_research_20260914/resident_pcg_v1/outline_reduce_v1/OUTCOME.md`: `noinline pilot_reduce` saved192–196bytes on three nonroot owners and zero on root. Linking still failed.
- `continuation_research_20260915/resident_memory_v1/OUTCOME.md`: adding noinline to `pilot_add` and `pilot_mul` after inspect-only saved1,900–1,952bytes of additional code. Linking still failed and the prospectively declared2,048-byte continuation threshold was missed.
- `continuation_research_20260915/resident_vector_v1/OUTCOME.md`: outlining sum/dot saved1,104–1,152bytes versus inspect-only, less than the scalar alternative. It was retired.
- `continuation_research_20260915/arithmetic_engine_v1/OUTCOME.md`: the shared arithmetic engine saved1,452–1,696bytes versus its ordinary-only reference. It still did not produce qualified grid fit; one partial image also missed the reserve.

The current source already marks inspect, division, reduce and finish noinline (kernel lines646,669,708,723). No retained `pilot_barrier_done`-specific outlining trial was found in the inspected history. That function has one source caller. Merely outlining it would move its body and add a call boundary; it does not by itself establish duplicated-body elimination. Another blind noinline trial is not recommended.

## Practical next decision

First establish the pending1D complete-row operator's actual linked footprint. If it leaves enough room, integrate the unchanged pilot mathematics with that simpler transport and requalify the resident lifecycle. This directly addresses the large combined transport-plus-solver footprint. It remains a proposal until the1D fit and resident numerical gates pass.

If the2D resident path is retained, the concrete code-size target is the10,212-byte callback and repeated scalar arithmetic/control within it. A useful intervention would need a source-to-emitted-code rationale and a measured all-owner reserve result; previously retired annotations are not a new solution. Removing live distributed buffers, shrinking capacities without a new matrix proof, or dropping explicit-residual/neutrality checks would change the experiment and is not justified by this diagnosis.
