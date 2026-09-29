# Checked 3000-row dense/sparse pair: correct, sparse is slower

The complete native simulator pair passed the independent numerical, clock,
source/compile identity and actual receipt/ACK joins. Each arm has one
observation on frame997, geometric40x25 ownership, three rows per PE, q55 then
q48, unchanged checked natural-CSL Neumaier arithmetic and the same root bracket.

| Observed device interval | Dense cycles | Sparse cycles |
| --- | ---: | ---: |
| Primary common root: cold setup + two H applications | 877,803 | 2,084,214 |
| Root-local setup through first H entry | 89,050 | 940,926 |
| Root-local two H entries through final consensus | 788,957 | 1,143,509 |
| Root-local H1 distribution | 185,476 | 319,014 |
| Root-local H1 row computation | 192,991 | 214,258 |

Sparse takes 2.37435 times the primary cycles. Its observed two-H post-setup
span is also about44.94% slower, so setup reuse alone does not rescue the current
implementation. Its setup span already exceeds the complete dense primary
bracket. Root-local spans have different endpoints from the common root bracket;
do not equate them or sum maxima from different PEs.

The sparse implementation reduces total link words per H from2,997,000 to
1,165,210 (including23,075 sparse headers), yet is slower in this checked
implementation. Its maximum compute-image static footprint is also larger:
39,072 versus34,592 bytes. Distribution includes packing, validation, reset and
synchronization; these measurements are not isolated network timings. The
row arithmetic is matched at source-operation level, but data access and emitted
instructions are not proved identical; sparse row intervals are also longer.

All6000 output words and40000 status words per arm passed exact checks. Sparse
runtime returned0 normally after4913.751 host seconds, with no simulator fatal,
timeout or surviving descendants. Host simulator duration is not device speed.
The full1117-file sparse evidence was received and ACKed, keeping shutdown
unarmed. Dense evidence and ACK were independently rechecked in the pair audit.

Evidence: `matched-native-pair-v1.json`, `matched-pair-audit-capture-v1`, and
both `*_natural_runtime_v1` trees. Sparse receipt SHA256:
`ddb66cfa5aedf78003b5e0d8986429c467aa80e6f09424a9be751ce638899153`.

## Decision

Do not promote this sparse implementation to the full solver. Do not launch
block3: it preserves the repeated mask scans/per-word structural checks and
increases copied and compact words. Independent source review agrees that it
does not plausibly address the dominant loss. Its prepared package remains
unlaunched and preserved.

Prepare a separately named prevalidated-static-plan executor with matched
metadata trust assumptions in both arms and range-level dynamic validity
handling. It requires fresh source tests, compile/initializer proof, runtime
and exact output/clock audits. Do not silently compare its fault model to the
old debug policy as if they were identical. No current result establishes an
accepted full solve, physical WSE performance, SDK superiority or a publishable
speedup. The negative finding concerns this implementation and test case.
