# Reproducing the ordinary control evidence checks

This namespace preserves the complete new compile and runtime evidence,
including sources, initialized images, compressed transport packages, all 85 raw
readbacks, numerical audit, process records, receipt and ACK. Failed local test
and custody-join versions remain included. The SHA256 manifest freezes every
file present before publication; its own bytes and the separate Git publication
operation are excluded from that manifest's members.

## Safe local inspection

Start with RESULT.md and comparison-v1/result.json. The six copied numerical
records in comparison-v1 bind the new ordinary result and historical accepted
controls. Their JSON calculations can be independently recomputed without an
SDK or numerical solve. The historical custody review is copied without changing
its date or treating it as a new review.

The terminal numerical audit binds a prospectively frozen auditor, explicit
policy 2, actual input and matrix, reference identity, 85 readbacks and the
original-order acceptance thresholds. The enclosing custody join binds the
returned 191-file inventory, exact byte identities, process ownership, no-fatal
scan, unchanged initialized ELF images, one-shot transports and receipt ACK.

The local comparison producer is compare_saved_results.py. It writes into a
fresh output directory and deliberately refuses to overwrite comparison-v1.
Likewise the terminal join and tests use exclusive result namespaces. Do not run
them over this frozen evidence tree merely to refresh a timestamp. Use an
isolated copy with separately named outputs and preserve the originals.

## Required historical dependencies

Source generators, compile/runtime wrappers and the numerical auditor refer to
pinned helpers under continuation_research_20260910, continuation_research_20260923
and continuation_research_20260928, as well as the FSAI admission/publication
tools. Their exact paths and hashes are recorded in each script, preparation,
binding and derivation record. The saved FP64 reference is local-only at
continuation_research_20260928/cho105_review_v1/reference-LOCAL-ONLY-v1/reference.npz
(SHA256 bd07f9f3f64cce6c76dbcd5aba246459cadb31dabb027225f936486245d98c3a).
It was not included in the remote solver payload.

Those older dependencies remain in the repository's earlier evidence layers;
the catalog's EVIDENCE.md and tools/find_evidence.py describe retrieving their
exact original paths. A Git clone alone is not promised to reconstruct every
historical binary dependency. This incremental namespace is complete for new
evidence, not a vendored SDK installation or independent standalone package.

## Do not launch archived operations

compile_once.py and runtime-tools-v1/adapter.py are preserved operational
history, not rerun instructions. Their one-shot namespaces are consumed.
Do not launch, recollect or re-ACK either job. No credentials are included;
key paths and instance identifiers document provenance only. The private archive
does not confer redistribution rights to third-party SDK or dataset material.

The record supports the specific saved-output and custody checks stated in
RESULT.md. It does not prove full trajectory replay, arbitrary process absence,
all possible ordinary implementations, generalization or publication readiness.
