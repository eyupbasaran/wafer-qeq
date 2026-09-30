# Exact factor construction comparison

Start with [RESULT.md](RESULT.md). This contains a positive, case-specific host
implementation result, not a claim of a new solver or native acceleration.
Both exposed sequences pass the registered dense-gather versus Jacobi total-cost
gate. All 324 endpoints pass independent numerical acceptance, and all saved
trajectories match the earlier fully replayed counterparts.

Review [PROTOCOL.md](PROTOCOL.md), [builder.py](builder.py),
[campaign.py](campaign.py), and the separately versioned
[storage amendment](../fsai_dense_gather_storage_20260930_v2/OPERATIONAL_AMENDMENT.md)
and [auditor repair](../fsai_dense_gather_storage_20260930_v2/AUDIT_REPAIR.md).
The original zero-solve disk failure and later audit-formatting failure remain
in the archive. There was exactly one completed 324-endpoint campaign.

## Evidence access

The branch `research/fsai-dense-gather-host-v1` contains all new source, notes,
JSON results and captures. Full new NPZ arrays are in the private Release
`research-fsai-dense-gather-host-2026-09-30`, asset
`QEq_DENSE_GATHER_HOST_COMPLETE_20260930.zip`. No large Pro upload is needed to
review the findings. A full file inventory with byte sizes and SHA-256 hashes
is in `../fsai_dense_gather_publication_20260930_v1/FULL_CONTENT_MANIFEST.json`.

The ZIP is an incremental archive of **all new evidence**, not a duplication of
every historical dependency. Its `workspace/` entries restore the two new source
directories and the small publication checker; `external/` entries contain the
complete new campaign, both audit captures, and final audit result from D:.
The original E1/E2 solver inputs, references and prior comparison traces remain
in their existing private Releases. The
[earlier restoration guide](../host_recurrence_dependencies_20260930_v1/README.md)
describes their hash-pinned retrieval. Both earlier ZIPs are required for a full
re-audit of old-to-new trajectory equality; reading this report needs neither.

`verify_archive.py` in the publication directory verifies every new ZIP member
and independently recalculates the four timing gates using only Python's standard
library. It accepts the archive path and writes a new receipt path, without
extracting, solving, accessing the network, or modifying any preserved record.
This checks archival integrity and cost arithmetic, not the numerical arrays.
The separate recorded SciPy/NumPy audit checks the numerical outputs.

The experimental launcher and numerical auditor deliberately retain their
historical deadlines. Do not edit them to rerun expired science. A future
experiment requires new authorization, namespace, admission and source freeze.

## Remaining limits

The dense copy consumes O(N^2) host memory: 72 MB on Water3000. It does not fix
PE memory fit. The strong water gate against the **original FSAI** still fails
its 10% condition (7.56% median saving). CHO's short total times and three repeats
need caution. Neither case is unseen, and the baseline is a matched instrumented
recurrence rather than a best-in-class production CPU solver. Existing native,
novelty and publication-readiness gaps remain.
