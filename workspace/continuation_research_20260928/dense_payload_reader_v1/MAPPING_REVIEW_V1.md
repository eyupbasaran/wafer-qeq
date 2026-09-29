# ABI27 outer mapping: focused source review

Reviewed `dense_runtime_tools_v1/adapter.py` at SHA-256
`2807c56c1d72d4b42a28988823dc605cc5f8b2bfe2ae75d96893b83f30e74d74`,
`provenance.py` at `1928fb63a13089438161c05b2f219bff7a72f308d0ced0c4f1d56f062019f3aa`
and `remote_runtime.py` at
`d5c48aabc2c7438f325dbae5ef735cf322ebf9be4d93bf6903471f1953a3e2ec`.
This review reads source only. No adapter, contract, reader, package, solver or
remote operation was invoked.

## Scientific mapping and local paths

The caller supplies explicit alias/path pairs. Their contents, not their chosen
directory spelling, must match the frozen admission/contract. Root still needs to
instantiate the actual mapping during a separately authorized future preparation.
No factory or actual mapping artifact is required now.

All paths below are relative to the existing workspace. Define:

- `I = continuation_research_20260926/resident_integration_v1`
- `R = I/dense_compile_v1/retrieval-v1/retrieved`
- `A = continuation_research_20260928/dense_admission_tools_v1/admission-v1`
- `P = I/portable-v1`

| Payload alias | Canonical preserved origin | Count |
| --- | --- | ---: |
| `source/<name>` | `R/source/<name>` (also identical admitted candidate source) | 1,004 |
| `build/<name>` | `R/build/<name>` | 1,018 |
| `admission/<evidence-name>` | `A/<evidence-name>`, exactly admission `evidence_files` | 17 |
| `admission/admission.json` | `A/admission.json` | 1 |
| `candidate-manifest.json` | `I/candidate-v2/dense/manifest.json` | 1 |
| `portable/{driver.py,contract.py,FREEZE.json}` | `P/{driver.py,contract.py,FREEZE.json}` | 3 |
| `fixture/{manifest.json,inputs.npz,initialization.npz}` | `P/fixture/{manifest.json,inputs.npz,initialization.npz}` | 3 |

The total is **2,047**. The published admission pin is
`b03119a35a18662d3266cf237ad3048d60cbfb104b73fcbfa7eb1bc190bd0ef6`.
The contract joins every source/build/evidence identity to that admission and
checks the candidate, portable freeze and three input fixture pins. Unknown,
duplicate, aliased or missing mapping entries fail before preparation writes.

## Local producer aliases

Use the fifteen exact origin/pin pairs already declared in the frozen admission
assembler's `PINS`, plus that assembler itself and the portable freeze:

| Alias group | Canonical origin |
| --- | --- |
| `control`, `ack`, `remote_compile`, `bootstrap` | `continuation_research_20260926/experiment_control_v2/{control.py,acknowledge.py,remote_compile.py,bootstrap.py}` respectively |
| `derive`, `prepare_inputs`, `prepare_runtime`, `endpoint`, `raw_auditor` | `I/{derive.py,prepare_inputs.py,prepare_runtime.py,endpoint_audit.py,raw_audit.py}` respectively |
| `static_checker` | `continuation_research_20260926/resident_compile_static_audit_v1/audit.py` |
| `initializer_checker` | `continuation_research_20260926/operator_source_v1/elf_audit_v1/audit.py` |
| `elf_parser` | `continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_initializer_replay_v1/elf_metadata.py` |
| `memory_checker` | `continuation_research_20260923/compensated_arithmetic_probe_v1/attempt-v1/retrieved/elf_gate.py` |
| `contract`, `driver`, `portable_freeze` | `P/{contract.py,driver.py,FREEZE.json}` respectively |
| `assembler` | `continuation_research_20260928/dense_admission_tools_v1/assemble.py` |

These are **17 local producer aliases**. Do not substitute outer transport
`experiment_control_v1` helpers for admitted `experiment_control_v2` producers.
The outer adapter intentionally uses v1 transport helpers; the producer hash
checks correctly distinguish these roles. Numerical producer files are only
read/hash-checked locally, not uploaded as additional scientific code.

## Consumed bytes and import layout

The scientific-byte cache is sound: each callback result is authenticated by the
contract, all scientific aliases must appear in the cache, both mapped-reader
contexts must exit successfully, and the same immutable bytes feed the payload
and tar archive. There is no scientific-file reopening between acceptance and
packaging. The inherited packer consumes the supplied bytes, not paths.

The uploaded tree is `scientific/` plus nine outer files (2,056 manifest entries;
the archive also contains `package-manifest.json`). The absolute driver path is
`scientific/portable/driver.py`. Its `import contract` resolves its sibling frozen
portable module. The distinct outer validator name is `abi27_contract.py`; no
outer `contract.py` is created. This is a source-level import-layout check, not
an observed SDK launch.

## Open finding at this reviewed revision

`launch()` calls `prepared()` and subsequently reopens `bootstrap.py` for
`run_once()` without joining that final consumed byte string to the verified
`value['bootstrap']` identity. Stability of each individual reader call does not
authenticate a replacement between calls. Root and the author have accepted the
finding. Retain the authenticated bytes or compare the final read's identity
before passing those same bytes to transport. A source revision and targeted
negative test must close this issue before this note can support release.

Scientific mapping has no identified blocker. This open final-transport join
means this note is **not an overall outer-adapter release approval**. It also
does not authenticate an actual future package, window or runtime, and does not
extend the ABI27 prefix-only loaded-matrix or numerical-acceptance scope.
