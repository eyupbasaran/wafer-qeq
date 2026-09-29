# FSAI reuse decision — E1, 29 September 2026

**360/360 numerical endpoints independently accepted. No preregistered robust
host-benefit gate passed. No native speedup or publication claim.**

Start with [the decision](workspace/fsai_reuse_decision_20260929_v1/DECISION.md),
then [the protocol](workspace/fsai_reuse_decision_20260929_v1/PROTOCOL.md) and
[publication gaps](workspace/fsai_reuse_decision_20260929_v1/PUBLICATION_GAPS.md).

Water997–1016, six arms (Jacobi/fixed-G/fresh-G × cold/cubic), three ordered
repeats. Fixed-G cubic reduces the instrumented setup-inclusive20-frame median
from7.431s to7.053s against cubic-Jacobi (~5.10%). All three paired runs are
lower, but the>=10% and separated-repeat-range gate fails. Fresh-per-frame
construction is much more expensive. Only conditional further feasibility
review is supported, not a long native launch.

This is a dedicated research branch. Historical focus branches and the original
September release remain unchanged. Text/source/receipts are under
`workspace/fsai_reuse_decision_20260929_v1/`; large NPZ traces are not Git blobs.

The complete new experiment and saved-output audit dependencies are in the private
[E1 release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-fsai-reuse-e1-2026-09-29).
Its full archive has1,042 source/evidence files and every member was SHA256-verified.
[Archive inventory](evidence/2026-09-29-fsai-e1/ARCHIVE_MANIFEST.json) and
[archive receipt](evidence/2026-09-29-fsai-e1/ARCHIVE_RECEIPT.json) bind the bytes.
The original19GB archive is not required to review this new saved-output audit.

Recorded limits: no full PCG/H-product bitwise replay, no independent
factor-construction replay, no OS reference-access trace, no global SPD proof,
no new holdout chemistry/trajectory, no closed-loop MD, and no native admission.
The requested first-four-hour scope is complete; later phases were not launched.
