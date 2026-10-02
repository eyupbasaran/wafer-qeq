# OpenMM critical review handoff

The strongest supported outcome is a reproducible numerical stopping-contract defect, with a plausible **short numerical software verification case study** as a publication direction. There is no publication-readiness or acceptance guarantee. This checkpoint adds an exact-arithmetic explanation and a small review packet; it does not add OpenMM endpoints or change earlier experimental claims.

## Review without a large download

The [critical-review packet](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-review-handoff-20261002-v1) is **129,888 bytes**. Its 31 payloads include every file in two new review/model directories, the unchanged earlier manuscript, the five-file official-API example and explicit provenance. All 31 were restored to a fresh directory and hash-checked; the restored exact model passed nine tests. The packet is complete for that stated review scope, **not** for all prior raw scientific evidence.

- [Turkish Pro prompt](evidence/openmm_review_handoff_20261002_v1/PRO_REVIEW_TR.md).
- [Research judgment and gaps](evidence/openmm_review_handoff_20261002_v1/REVIEW_DECISION.md).
- [Private upstream report draft](evidence/openmm_review_handoff_20261002_v1/UPSTREAM_REPORT_DRAFT.md), not submitted or sent.
- [Exact model explanation](evidence/openmm_exact_stopping_model_20261002_v1/TECHNICAL_NOTE.md), [tests](evidence/openmm_exact_stopping_model_20261002_v1/test_model.py) and [separate audit](evidence/openmm_exact_stopping_model_20261002_v1/AUDIT.json).
- [Manuscript source](evidence/openmm_manuscript_20261002_v1/manuscript.tex) and [publication route](evidence/openmm_manuscript_20261002_v1/PUBLICATION_ROUTE.md). PDF compilation failed at infrastructure setup; only source is available.
- [Previous experimental checkpoint](../2026-10-02-openmm-disorder-and-repair/README.md) and its [verified upload receipt](../2026-10-02-openmm-disorder-and-repair/PUBLICATION_RECEIPT.json).

## What the last model establishes

Three constructed positive-definite systems show incorrect success without floating-point rounding. Eight further deterministic matrices preserve all exact constrained-CG charge iterates under three scalar preconditioner scales. A separately implemented check verifies 102 saved trace rows. The constrained weighted-projection denominator is essential; naively multiplying stored normalized source weights would change neutrality and would not be a valid invariance test.

These are executable algebra checks, not new library failures, chemical samples, external reproduction or a production repair. The previous counts remain **504 distinct native-PME endpoints, 460 residual passes and 44 violations**. The later three exact cold-zero violations on disordered geometries remain separate from the failed three-geometry retained-history prediction at a 1 V half-bias and its five failed comparison controls.

## Remaining decisive gaps

External execution, maintainer contract and breakdown-policy review, optimized-platform validation, and practical application materiality remain unestablished. No MD, public issue, pull request, maintainer contact or submission has occurred. An extra same-host script does not satisfy those independent checks. The user-authorized window ends at **09:00 UTC on 2 October 2026, noon in Istanbul**; this predeadline checkpoint does not infer a later window.

[MANIFEST.json](MANIFEST.json) describes every packet payload and origin. [ARCHIVE_RECEIPT.json](ARCHIVE_RECEIPT.json) binds its ZIP and restoration checks. [STAGE_RECEIPT.json](STAGE_RECEIPT.json) verifies the byte-identical readable copy. The private Release upload is confirmed separately by `PUBLICATION_RECEIPT.json`, generated after upload, not by local packaging alone. Earlier complete archives and all old refs remain preserved.
