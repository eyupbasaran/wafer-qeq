# Reproducing the physical mode zero specialization review

This namespace contains a frozen 3000 row source candidate and exactly one
compile-only operation. Start with PROTOCOL.md and the terminal RESULT.md.
No simulator or numerical endpoint result is implied by source test success.

## Local source checks

Run test_source.py and test_compile_adapter.py with Python 3 and bytecode
generation disabled. They inspect local pinned bytes and reject selected
mutations; neither test launches a compiler, simulator or network request.
The candidate contains 1009 source files, of which only
hypersparse_spmv/pe.csl differs from the authenticated pruned ABI28 parent.
Every surviving function is checked against its exact physical mode zero
projection and all other files are byte identical. This is a source argument,
not a compiled equivalence or numerical accuracy certificate.

derive.py can generate the same source into a separate fresh output directory.
Its default candidate-v1 namespace is already consumed and must not be reused.
The candidate's outer manifest is authoritative; inherited source-manifest.json
inside source is historical provenance and is not silently rewritten.

The one source test setup correction is documented in LOCAL_TEST_HISTORY.md.
The accepted candidate bytes did not change. Terminal audit test transcripts
are retained, including their script hashes and exit statuses.

## Evidence custody

The compile-v1 records bind the source manifest, package, prepared bootstrap,
remote namespace, boot identity, process start ticks, compiler command and
termination, all returned receipt files, and the single receipt acknowledgment.
The original raw compiler outputs are retained even when compilation fails.
Compiler temporary files excluded from transport remain named and hashed in
the remote retrieval manifest; they are not silently presented as locally
retrieved bytes. A linked image's absence does not reveal an exact overflow
size or certify how many bytes the specialization would save.

audit_compile.py consumes the existing local receipt, package, source, process,
ACK and idle observation and reruns the local tests. It writes terminal-audit-v1
exclusively. Use an isolated copy and a fresh output name if independently
reproducing that audit, preserving the original record.

## Dependencies and limits

Pinned historical helpers come from continuation_research_20260923,
continuation_research_20260926, continuation_research_20260928 and
fsai_native_compile_20260929_v1. Exact paths and hashes are recorded in
compile-v1/admission.json and the adapters. Historical dependencies are in the
repository's earlier evidence layers; EVIDENCE.md and tools/find_evidence.py
describe original-path retrieval. This incremental archive is not a vendored
SDK or a claim that a plain clone reproduces every historical dependency.

The source specialization, launch and audit were reviewed by the root author,
not by an independent external reviewer. Dynamic communication, numerical
output, full recurrence replay and accepted-solution timing are not qualified
by this compile-only stage. The source proof assumes the admitted physical
mode zero call and absence of arbitrary memory corruption.

compile_once.py and observe_once.py record historical one-shot operations;
they are not invitations to relaunch, recollect or re-ACK consumed jobs.
No credential material is included; key paths and infrastructure identifiers
only document provenance. The private archive does not grant redistribution
rights to third-party source, SDK or dataset content.

The SHA256 manifest freezes the complete new namespace before publication,
excluding its own bytes and the separate publication-operation directory.
All prior ordinary-control evidence remains unchanged. Private Git publication
verifies exact local copy bytes, the remote commit ref and downloaded manifest;
it is not a second full download of every remote file.
