# CHO105 runtime custody: ready for root-only preparation

Source preparation and local tests only. The author has performed no actual
runtime preparation, SSH, compiler, simulator, SDK or ACK operation. Root owns
every such action. Scientific acceptance remains a separate terminal audit.

## Fixed operation

One cold ABI29 solver start,105real rows,5x7PEs,200-update /400-H compiled caps.
Only the210chi/B input words are uploaded. No reference archive, host matrix,
reference-preparation source, supplied solution or numerical steering enters
the runtime payload. The only fixture files packaged are the exact candidate
manifest, inputs.npz and matrix-arrays.npz. Complete compiled inventory retains
35compute plus14auxiliary images; it does not filter the I/O images away.

The portable contract/driver are pinned to the author's final freeze. Admission
joins the actual successful compile receipt and unarmed ACK, all35initialized
images/315objects, exact source/build inventories, and the independent v2 ELF
and source-review result digests. Its evidence_files keys are canonical relative
paths resolved against admission.parent. Opaque evidence cannot be NPZs or have
reference/oracle/host-matrix names. The payload allowlist is closed.

The driver uses the agreed CLI: `--build --fixture --output --admission
--admission-sha256 --arm sdk`. Its83reads preserve every declared initial/final
dynamic word and full static matrices. Collection verifies the exact lifecycle,
one H2D/start, compiled400H cap and readback-only flags. It does not claim solver
convergence, valid performance or numerical acceptance from readback success.

## Timing and custody

Simulator command limit3600s; runner3780s; outer supervisor3840s. Reserve180s
publication,240sretrieval and120sACK: total4380s, below the4500srequested cap.
Both local launch and remote bootstrap require this full reserve to fit before
2026-09-28 21:00UTC. Remote root/UID, pinned instance/boot, exact guard, all-prior-
jobs-received and no-conflicting-runtime checks are inherited. Shutdown is not
requested or armed. A timeout/failure consumes the operation; no automatic retry.

Source-independent process_support.py is byte-for-byte unchanged. The old
bootstrap is unchanged except its complete4380sreserve check; generated progress,
collection and ACK templates are byte-identical for the same manifest arguments.
The local remote_runtime.py wrapper expands to a self-contained packaged runner;
the remote payload never depends on workspace paths or the legacy source tree.

## Tests and limitations

Ten bounded local tests pass in tests-v2 (0.753s). They cover source pins, complete
bounds, self-contained runner syntax, inherited custody template identity, fixed
allowlists/relative evidence, full synthetic provenance, removed auxiliary ELF,
forbidden extra/reference payload, false receipt, admission mutations, portable
versus stdlib session checks and explicit local collection path resolution using
the actual immutable admission. Process spawning is blocked inside the tests.
No actual prepare function was invoked. Root must review and perform its own
actual local preparation before considering launch. Tests-v1 is preserved; its
synthetic session omitted H_applications_cap, now explicitly tested/enforced.

## Root-only commands

Prepare with adapter.py `prepare --arm sdk --compile-control
continuation_research_20260928/cho105_compile_v1 --admission
continuation_research_20260928/cho105_admission_v1/evidence-v1/admission.json
--harness continuation_research_20260928/cho105_portable_v1 --fixture
continuation_research_20260928/cho105_resident_v1/candidate-v1 --output
<fresh-runtime-directory> --runtime-seconds3600 --versionv1`.
Supply arguments as separate tokens (`--runtime-seconds 3600 --version v1`).

Only after reviewing the prepared package may root separately invoke launch,
progress, collect, verify-ack and acknowledge with the same output directory.
The fresh namespace is `/home/ubuntu/qeq-cho105resident-20260928-runtime-v1`.
Never prepare or launch against a preexisting/uncertain namespace.
