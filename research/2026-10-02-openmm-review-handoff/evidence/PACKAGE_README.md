# Compact OpenMM research review packet

This packet is for critical review, not a claim of publication readiness. It contains every file in the two new exact-model and review-handoff directories, the unchanged earlier manuscript files, and the five-file official-API cold-zero reproducer. It does not contain the complete prior raw experiment archives, native binaries, official wheel, toolchain, or an operating-system image. Those remain in the explicitly linked private Releases.

Start with [the Turkish Pro prompt](openmm_review_handoff_20261002_v1/PRO_REVIEW_TR.md), then [the research judgment](openmm_review_handoff_20261002_v1/REVIEW_DECISION.md). The [private maintainer draft](openmm_review_handoff_20261002_v1/UPSTREAM_REPORT_DRAFT.md) is not a sent issue. The [manuscript source](openmm_manuscript_20261002_v1/manuscript.tex) remains a human-review draft; PDF compilation failed at infrastructure setup and layout is unverified.

The [exact model note](openmm_exact_stopping_model_20261002_v1/TECHNICAL_NOTE.md) has a dependency-free Python test companion. The small official-API example is in `minimal-reproducer/`; it needs an existing OpenMM environment and is not automatically executed by extraction. No script installs dependencies or starts MD. The full past experimental increment is the [disordered geometry Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-disorder-and-repair-20261002-v1); it links the earlier evidence chain.

`MANIFEST.json` records the origin, role, bytes and SHA-256 of each included payload. Inclusion of a report is not independent verification of its conclusions. Outside access to private GitHub URLs requires the owner's authorization; this packet does not make the repository or any evidence public.
