# ABI27 future runtime validation glue

Source and synthetic tests only. No actual admission, package, runtime or future
window has been created here. The module has no command-line entry, transport,
preparation, SDK, compiler, solver, reference loader or write function.

## Interfaces

- `trust_document(raw, expected_sha256)` validates an externally frozen local
  binding. Root must supply the expected SHA independently. The closed document
  contains `schema="dense-abi27-provenance-binding-v1"`, `ABI=27`, `arm="dense"`,
  file identities for `admission`, `assembler`, `source_manifest` and
  `portable_freeze`, and all 15 `producer_identities`. Identity objects contain
  typed `bytes` and lowercase `sha256`. This tool cannot create that binding.
- `verify_package(names, read_blob, trust_raw, trust_sha256, producer_names,
  read_producer)` authenticates a closed existing scientific payload and the
  local producer sources. The callbacks read bytes; they must reject links,
  cross-root paths and concurrent file changes. No callback is executed as code.
  Root's future outer package must separately bind its supervisor and transport.
- `verify_session(names, read_blob, admission_raw, trust_raw, trust_sha256)`
  joins returned result/metadata/aggregate/raw-file bytes to the exact actual
  admission and frozen lifecycle. It does not decode NPZ arrays or run an audit.
- `classify_audit(raw, externally_pinned_audit_sha256, session)` joins an
  externally pinned existing raw-auditor output to that exact session. It
  preserves cap, reported-error, zero-RHS failure and independent-gate failure
  as numerical nonacceptance. Reason 1 with passing unchanged gates is labelled
  `NUMERICALLY_ACCEPTED_PENDING_OUTER_CUSTODY`, never native qualification.

The prospective payload has exactly 2,047 files: 1,004 source files, 1,018 build
files, 17 admission evidence files, admission JSON, candidate manifest, three
portable files and three input fixture files. Its paths are fixed:
`source/`, `build/`, `admission/`, `candidate-manifest.json`,
`portable/{driver.py,contract.py,FREEZE.json}` and
`fixture/{manifest.json,inputs.npz,initialization.npz}`.
The reference, oracle code, endpoint/raw auditors, mock captures and supplied
solution states are excluded. Authenticated local producer code is read for
hashing and is not part of this scientific payload, except driver/contract.

## ABI27 scope

The exact successful session reports no `runtime_sessions_requested` field.
It has one constructor/load/run/input upload/start/stop and 28 D2H operations:
seven initial, one prepared-input echo and twenty final. The validator enforces
all 34 SDK operation records and 68 begin/end events. Only chi/B is uploaded.

CSR values and columns cover the first 16 slots per owner. Row pointers and
owner tags are complete. Full runtime CSR persistence and unread-tail flags
remain false. Complete static ELF initialization proof cannot upgrade that
readback scope. Raw widened-u16 upper halves are preserved as opaque bytes;
there is no zero-upper-half requirement. The frozen ABI27 raw auditor decodes
the low halves and joins every transfer to the aggregate capture.

This glue does not use ABI30's 85-transfer grammar, parallel-Neumaier empirical
dot bounds or an SDK accumulation-policy selector. ABI27 first Hp and final Hq
replay remain the responsibility of its existing source-specific auditor.

## Remaining release obligations

A future root workflow must independently authenticate actual admission
production, the raw-audit execution and all producer dependencies; enforce a
new explicitly authorized calendar/resource bound; and join the exact runtime
source/build/input package to process ownership, boot identity, one launch,
terminal receipt, raw results, fatal/timeout/descendant checks, and actual ACK.
This module deliberately cannot supply or substitute for those observations.
No `PASS` returned here proves loaded execution, liveness, scalar arithmetic,
convergence, full matrix persistence, hardware performance or publication merit.

## Tests

`test_contract.py` uses synthetic in-memory metadata and opaque mock bytes.
It blocks network socket creation and child processes. The positive package
test temporarily substitutes fake identity constants inside its test scope;
production constants and actual evidence are unchanged. It creates no package
or admission on disk and performs no scientific computation. A source-only
test compares the literal schemas/pins against the reviewed assembler and the
literal transfer definitions against the preserved portable contract.

The first completed test run exposed a transcription error in the ELF-parser
SHA constant. The constant was corrected to the preserved producer's exact
identity and an all-producer AST comparison was added. That run was local and
synthetic; no actual evidence was affected. Final test/freeze records are saved
separately after independent source review.
