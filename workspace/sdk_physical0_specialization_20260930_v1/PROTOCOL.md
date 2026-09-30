# Accurate SDK physical mode zero specialization

This is one source specialization and, subject to passing local review and a
fresh VM admission check, at most one complete 3000 row compiler invocation.
Its purpose is to test a specific remaining capacity hypothesis, not to claim
a new algorithm, a faster solve, or a publishable result.

## Why this test is distinct

The preserved pruned ABI28 candidate removed only the unreachable kernel
Q_READY branch. Its native module still contains ordered Kahan dispatch arms,
private arithmetic cells, packet state, and a packet initialization loop.
The latest ordinary CHO105 candidate already assigns physical mode zero at
entry, so assigning zero alone is not a new solution. This candidate explicitly
removes the entire legacy only source graph and its private initialization.

The previous CHO ELF review identified 144 bytes of such private objects at
small size, corresponding to 984 bytes at full dimensions. Its 1536 bytes of
legacy source line attribution are not a guaranteed removable code size. The
full size geometry projection exceeds the 48128 byte gate by considerably more
than the private data alone. Thus memory fit is uncertain and may still fail.
There is no numerical estimate offered as a fit certificate.

## Frozen scope

Use the authenticated sdk_resident_pruned_v1 candidate as parent. Change only
hypersparse_spmv/pe.csl. Keep all 1008 other source files byte identical,
including the solver, matrices, layouts, exports, host interface, and timing
hooks. Keep ABI28 because its externally observed interface is unchanged;
the new source manifest and fresh namespace distinguish this build.

The native module retains every parallel Neumaier arithmetic statement and
live directional buffer, task, queue and correction array. It retains native
status, hq_phase, error and regularity checks, q_column_bits poison observation,
output observation, and reset semantics for all observed fields. Delete only
the nine physical mode one dispatch blocks, ten legacy only functions, and
their private declarations and reset writes. Keep the mode zero postcondition.
The internal start_h guard now rejects any nonzero physical mode. The unchanged
kernel has exactly one start_h call and passes literal zero. Logical checkpoint
Hq remains live and continues to use the accurate parallel Neumaier operator.

The source argument assumes valid admitted host calls, normal compiler
semantics and no arbitrary memory corruption. It is not a machine code proof,
full recurrence replay, or permission to omit later numerical qualification.

## Gates and stopping rule

Local checks must authenticate the closed parent inventory, constrain the
exact edit surface, prove literal zero at the sole call site, preserve all
surviving function text after the specified deletions, and reject mutations
to live arithmetic, poison observations, exports, mode calls and source pins.

If these checks pass, root may prepare one fresh compile only operation with
the pinned SDK and VM. The unchanged capacity rule is every image ending at
or below 48128 bytes with the 1024 byte reserve intact. A link failure consumes
this candidate. No annotation or compiler flag sweep, changed geometry,
weakened audit, automatic retry or simulator launch follows from this protocol.

For native admission reserve at least 4380 seconds for the existing bounded
compile, cleanup, custody, local image audit, publication and safety margin.
Compilation is capped at 1200 seconds and the outer supervisor at 1440 seconds.
The operation deadline must precede the overall 30 September 05:00 UTC window.
The compiler adapter must enforce these values and one shot namespaces. Give
the user advance notice immediately before the remote launch. Verify current
boot, process census, guard and shutdown unarmed status. Root operates alone.

Even a successful link would only close a resource feasibility gap. A matched
accepted full solve comparison still requires independent qualification and a
demonstrated full duration bound; extrapolating the two H pilot is insufficient.
No full solve is admitted here.

## Existing evidence

- continuation_research_20260928/sdk_geometry_capacity_v1/LEGACY_MODE_DIAGNOSIS.md
- continuation_research_20260928/sdk_geometry_capacity_v1/REPORT.md
- continuation_research_20260928/sdk_pruned_compile_v2/retrieval-v1/retrieved/logs/compile.stderr
- continuation_research_20260928/resident_coordinator_contract_v1/DESIGN.md
- ordinary_control_20260930_v1/RESULT.md

The ordinary control removes the basis for a meaningful selective precision
advantage on the accepted small case: only 30 root cycles separate the saved
runs, which are not contemporaneous matched repetitions. No custom full size
speedup or publishable contribution has been established.
