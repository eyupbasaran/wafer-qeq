# Independent ABI27 runtime-glue review

28 September 2026. Verdict: **GO for the local validation source below.** No
blocking compatibility or acceptance-classification issue was found. This
verdict grants no runtime authority and does not establish native execution.

## Exact reviewed files

| File | SHA-256 |
| --- | --- |
| `dense_runtime_contract_v1/contract.py` | `fc1300ae26e16fc2dafb785efa271e0c507562411d63da25a2c004b5cff83f46` |
| `dense_runtime_contract_v1/test_contract.py` | `b6c02d8fd634a3732f648a64c68ffea34982620849cd621ef9cea4156930786d` |
| `dense_runtime_contract_v1/README.md` | `8c51000fd73508cf97cd125e41e1795d68ba788219a4802a870d7fea12f916aa` |

All three files were read completely. The preserved ABI27 portable driver and
contract, raw auditor and endpoint auditor were checked against the new grammar;
the inherited endpoint's reason/status returns were checked directly. The
author's `TEST_RESULTS_V1.json` reports 19 synthetic groups passing in 1.430 s.
This reviewer inspected that record and test source without rerunning tests.
The actual root-published compile admission's SHA was confirmed as
`b03119a35a18662d3266cf237ad3048d60cbfb104b73fcbfa7eb1bc190bd0ef6`.
No validator invocation, binding or payload creation, SDK, numerical audit,
reference load, solver or remote operation was performed during this review.

## Compatibility and provenance

- The closed admission grammar and all 15 producer pins match the reviewed
  assembler. The trust document requires a separately supplied root SHA; the
  module cannot establish trust by generating its own binding.
- The closed scientific payload has 2,047 files. Source, build and nonnumeric
  evidence identities come from the authenticated admission; cold fixture and
  portable sources are separately pinned. References, supplied solutions and
  numerical-auditor code are excluded from the payload.
- Successful session fields match the actual frozen driver, including its
  absence of `runtime_sessions_requested`. Counts remain one constructor,
  load, run, input upload, start and stop, with 28 D2H reads. The 34 ordered
  operations and 68 begin/end events match the driver's call sequence.
- Plan fields and counters reject bool/int substitutions. Nested session,
  metadata and recorded-provenance joins preserve JSON scalar-type distinctions.
  Every aggregate and raw archive is checked as full opaque bytes before the
  separate frozen raw auditor performs decoding and numerical work.
- ABI27's widened-u16 upper halves are preserved and are not required to be
  zero. Its CSR values/columns remain 16-slot prefixes. No ABI30 85-read plan,
  selective policy or parallel-Neumaier error bound was imported.

## Numerical classification

The reason/status branches agree with the existing endpoint auditor. A reported
source error (reason 3) legitimately lacks an endpoint-pass field; it remains
nonacceptance. Iteration-cap and zero-RHS failures (reasons 2 and 4) cannot be
promoted by a true pass flag. Reason 1 can still fail the independent endpoint
gates. Only its unchanged successful outcome is labelled
`NUMERICALLY_ACCEPTED_PENDING_OUTER_CUSTODY`, with native execution, full solver
qualification, performance and publication claims all false.

This classification relies on an externally authenticated execution of the
frozen raw/endpoint auditor. It is not a second numerical evaluator: a hash
supplied by an untrusted caller would not establish that the auditor ran. The
README and interface comments state this boundary explicitly.

## Obligations outside this module

Future filesystem callbacks must reject links, cross-root paths and file races.
The outer workflow must bind the prospective trust SHA, current runtime
authority, complete payload and process ownership, and preserve actual boot,
deadline, one-launch, terminal receipt, raw results, fatal/timeout/descendant
checks and ACK evidence. Static compile admission is historical evidence and
cannot substitute for any of these observations.

Full loaded CSR persistence, dynamic ELF symbol placement, stack safety, all
intermediate arithmetic and a complete trajectory theorem remain unproved.
Nothing reviewed here constitutes a successful 3,000-row solve or a speedup.
