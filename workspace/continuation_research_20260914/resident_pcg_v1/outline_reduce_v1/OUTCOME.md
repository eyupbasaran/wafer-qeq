# Outlining pilot_reduce: negligible saving, link still fails

The single-keyword ablation did not address the dominant code growth. It saved
192--196 raw instruction bytes on three selected owners and nothing on root
owner 999. Data and BSS did not shrink. The pilot still failed PE-memory linking.
This is a negative compiler experiment, not a solver-fit or performance gain.

## Exact experiment

The successful source preparation is `candidate-v2`. Its kernel is 43,561 B,
SHA-256 `dfa3f982f02d8a226a99e953050e6f6b485af94931a71ae5670e6b2d94e72ed2`.
The only change from the previous PCG kernel is the nine-byte `noinline ` prefix
on `pilot_reduce`. Reversing it restores the complete original source. All matrix
initializers, layout, native modules, arithmetic bodies, observations and guards
remain unchanged. The incomplete local candidate-v1 remains preserved.

66 local tests passed before launch: 29 generation/source/consensus tests,
12 transport/lineage/scope tests and 25 prospective linked-diagnostic tests.

After explicit user approval, one SSH connection invoked one compiler bounded
to 240 s. The compiler ran for 80.938 s and exited 1. It did not time out; the
process supervisor recorded known termination with no surviving descendants.
Runtime sessions, scientific entrypoints, retries, cleanup and shutdown were zero.

All 1,053 returned files and 1,019 packaged inputs were independently verified.
Receipt SHA-256:
`175664a38273d0be8f6220c2a569232379a23231b22afc61a9cdd93e51c074c4`.
Retrieval took 102.000 s, which is orchestration time, not device performance.
`PASS_COMPLETE_RETRIEVAL` and `PASS_OUTLINE_OBJECT_CAPTURE_ONLY` describe custody
and complete four-owner object capture. The compiler's result remains failure.

## Measured change against the previous PCG pilot

These are matched ELF ET_REL snapshot measurements in bytes, not linked SRAM
endpoints or final overflow amounts. The exact nine matrix arrays establish
each owner pair. Both independent reviews reproduced the comparison.

| Owner | Previous raw .text | Outlined raw .text | Reduction | BSS/data change |
| --- | ---: | ---: | ---: | ---: |
| 0 | 39,784 | 39,592 | 192 | 0 |
| 41 | 41,448 | 41,256 | 192 | 0 |
| 519 | 41,700 | 41,504 | 196 | 0 |
| 999 | 41,492 | 41,492 | 0 | 0 |

The three nonroot changes are 188/188/192 B less in `sys_mod.sys_mod.f_rpc` and
only 4 B less in `barrier_done`. On root 999 no function size changes. The large
callback still occupies 16,584--17,912 B. No meaningful callback-size reduction
was demonstrated, so this flag should not be promoted as the memory solution.

The new nonroot RPC relocation reference to `pilot_reduce` supports a changed
call boundary there. A single callback relocation does not establish how many
calls are inlined; common-tail merging or shared address materialization can
also produce few relocation entries. The earlier source/relocation observation
was a hypothesis, and this ablation did not support it as the dominant cause.

All canonical static object names and extents remain unchanged. The stack buffer
is still 128 B, its marker 2 B, and the east/west row scratch buffers 240 B each.
These facts do not prove unchanged dynamic call depth, spills or stack safety.

Nineteen partial ELF files were produced, all compile-only stubs for owners
500--518. No selected full-kernel ELF linked. The prospective linked-image
analyzer was therefore not run, and no linked reserve pass is claimed.

## Next decision

Prioritize source/instruction attribution inside the expanded callback before
choosing another change. Do not infer that outlining its whole body or adding
more noinline flags will solve the problem. Preserve the original failed pilot
as the comparison baseline rather than accumulating an ineffective setting.

The new `linked_diagnostic.py` has one explicit future audit correction:
pilot_clock6B is required on root 999 and may be absent on nonroots. Its 25
synthetic tests preserve every other backing/observation requirement and the
48,128-byte static-end threshold. No preserved validator was modified.

Source-line attribution is a separate local investigation in
`../dwarf_attribution_v1`. No additional SSH or compiler invocation is included
in that work. Unsupported DWARF relocations must remain an explicit limitation.
That local capability probe has now completed: the reader rejects target
relocation type6. No source-line byte attribution was produced; an SDK-aware
reader is needed for the next measurement. See the local investigation's outcome.

Current guard job `resident-outline-reduce-compile-v1-20260914` is awaiting_results;
automatic shutdown is not armed. The VM was left running. The prior paired job
was acknowledged only after the new durable job began. No old file was removed.

Evidence: `compile-v1/result.json`, `compile-v1/retrieved/logs/pilot.status.json`,
and `../memory_probe_v1/outline-reduce-object-audit-v1/result.json`. The local
object comparison passed in 0.260 s; see `object-audit-launch-v1/result.json`.
