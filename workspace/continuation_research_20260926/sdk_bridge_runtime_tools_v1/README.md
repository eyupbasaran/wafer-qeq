# SDK two-H runtime custody

This is a source-only controller. Its author has performed no prepare, launch,
SSH, SDK, compiler or simulator operation. The root operator alone owns those
steps. Actual compile evidence, independent initializer admission and an actual
receipt ACK are mandatory before local runtime preparation can succeed.

## Resource bound

The SDK-specific prospective runtime limit is 3,600 seconds. The runner limit is
3,780 seconds, the outer limit is 3,840 seconds, and publication reserves another
180 seconds. Both local launch and remote bootstrap require the whole relevant
bound to fit before 19:00 UTC on 26 September 2026. There is no retry.

This is a separate algorithm-specific budget. The accepted historical ordinary
SDK single-H run took 1,266.933417807 host seconds. Twice that is 2,533.866835614
seconds; 3,600 allows 1,066.133164386 additional seconds (42.1%). The new wrapper
has extra history retention and different scheduling, so this is not a promise
of completion. A timeout is failure. Partial timing cannot become a performance
result. The current dense/sparse pair retains its original 5,400-second bound.

## Exact reuse and transformations

`adapter.py` authenticates the previous runtime adapter, remote runner, v1
compile control/bootstrap/ACK templates, and SDK compile adapter v2 by SHA-256.
It compiles a narrowly transformed copy of the previous adapter in memory. No
existing source is edited. Import removes the base `main` dispatch and performs
no operation.

The transformations are:

- SDK-only arm, schema, namespace and job names.
- SDK-specific 3,600-second resource limit and complete ten-parameter geometry.
- The matrix fixture alias points to the authenticated retained packed matrix.
- The successful readback-only status and session verifier accept the SDK ABI.
- The compile verifier uses the exact SDK v2 adapter and checks its prepared
  package before the inherited actual-receipt verification.

The generated bootstrap, read-only progress/collector, and explicit ACK code
are byte-for-byte equal to the previous runtime adapter's generated code for
the same manifest arguments. They retain boot/instance checks, one fresh
namespace, all-prior-jobs-received checks, no conflicting compiler/runtime,
owned process groups, bounded logs/traces, receipt publication, exact retrieval,
and manual received-then-cancel ACK. They never start or stop the VM.

`remote_runtime.py` preserves the previous runner except for the SDK schema,
full geometry, bound, readback-only status and session verifier. The verifier
is standard-library-only because the outer supervisor runs outside `cs_python`.
It authenticates the frozen contract bytes, enforces the same exact lifecycle
and 63-read census, and additionally requires returned provenance to equal the
actual packaged admission. Local tests compare this verifier against the
independent portable contract and apply invalid-count and scope mutations.

## Evidence boundary

`provenance.py` requires the exact candidate, fixture, two-vector input and matrix
archive hashes; closed build/source inventories; the actual compile receipt and
unarmed actual ACK; all 1,000 compute images; all 9,000 matrix objects; memory and
PT_LOAD headroom; the independent replay; and frozen portable driver/contract.

The transpose plan has authenticated source-replay evidence. Direct compiled
transpose-constant proof is absent. Runtime matrix prefixes are sampled; this
does not establish full runtime matrix persistence. Full all-owner lifecycle,
transpose histories, numerical outputs and timing remain independent terminal
audit requirements.

The closed remote package contains only the compiled tree, two portable harness
files, input/matrix fixtures, standard-library custody helpers and opaque
admission evidence. Oracle NPZs, numeric result files, the local numerical audit,
and reference output arrays are not allowed. The retained matrix archive also
contains its old input RHS; the harness authenticates that archive but uploads
only the new `input_bits` and `run_config` from the new input archive.

Retrieval status proves complete readback custody only. It never asserts native
numerical correctness, a performance improvement, full-solver success or a
publication result.

## Local tests

`test_custody.py` tests syntax and authenticated dependencies, exact prospective
bounds, unchanged generated custody transports, source-anchor drift, a complete
synthetic provenance join, forbidden package extras, admission mutations,
historical/incomplete replay rejection, canonical paths, and portable-session
equivalence. Synthetic tests do not qualify an actual compiled bridge.

The independent harness freeze is now pinned at
`30f8ce0d2191b89087c3bc8e4ec4b30e0c3b7f4182f4cfed609fdf241e53073a`.
The final reviewed initializer auditor and admission assembler are also pinned
and must be preserved as opaque admission evidence. The structured freeze
document is retained, while only its two portable files enter the package.

The final suite also executes the actual `prepare` function against synthetic
copy fixtures, with mocked prior custody and no network. It verifies the SDK
compile-verifier call signature and evaluates the actual runner's memory-call
expression against a synthetic inspector to confirm all ten compiler parameters
and fabric offsets are passed. These are integration tests, not a real runtime
preparation or an actual ELF inspection.

## Root-only use after actual compile and admission

Use `adapter.py prepare --arm sdk --compile-control <actual-compile-root>
--admission <actual-admission.json> --harness ../sdk_bridge_harness_v1
--fixture ../sdk_bridge_fixture_v1/fixture-v1 --output <fresh-runtime-directory>
--runtime-seconds 3600 --version v1`. Preparation does not contact the VM.

Separate explicit actions are `launch`, `progress`, `collect`, `verify-ack` and
`acknowledge`, each with `--output`. Root must complete the independent native
and numerical audit before reporting a valid measurement. Source review and
synthetic tests alone do not authorize or qualify runtime execution.
