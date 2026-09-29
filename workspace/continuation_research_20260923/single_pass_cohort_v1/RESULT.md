# Single-pass inner projection: four additional temporal pairs

All eight fixed CPU cases and the independent saved-output audit passed. Both arms start from zero and share each frame's matrix, vectors, and fixed permutation. Only the search-vector and recursive-residual projections change from two passes to one. Initial and checkpoint projections remain two-pass; all accuracy gates and checkpoint rules are unchanged.

| Frame | Baseline SUMs | Candidate SUMs | Baseline H products | Candidate H products |
| --- | ---: | ---: | ---: | ---: |
| 998 | 596 | 486 | 61 | 61 |
| 1004 | 596 | 486 | 61 | 61 |
| 1010 | 606 | 486 | 62 | 61 |
| 1016 | 596 | 486 | 61 | 61 |
| Total | 2,394 | 1,944 | 245 | 244 |

Both arms perform 24 accurate checkpoint products. Ordinary products total 221 for the baseline and 220 for the candidate. The candidate saves 450 logical scalar reductions (18.80%) without increasing matrix-product work on any of these four pairs. All endpoints meet the same independent represented-H32 residual, charge-error, and scaled-neutrality gates.

The previously completed frame997 pair is separate: 596 to 486 reductions, with 61 H products in each arm. It was not rerun. The four new frames are a preselected stride-six sample from one water trajectory. They are correlated temporal cases, not four independent workloads.

The audit replays scalar/vector recurrence, pass counts, checkpoint decisions, and operation counters using saved H products. It does not independently recompute every H product. Endpoint validation uses each frame's separately checked FP64 reference for the represented H32 problem. See `audit-result-v1.json` and `audit-capture-v1/result.json`.

The source cases use SciPy FP32 ordinary products and a full-row FP32 Kahan checkpoint model. These operation-count savings are not native cycles, hardware collective counts, or an established end-to-end speedup. Removing an unnecessary projection pass is an engineering simplification, not a new algorithm or a publishable contribution by itself.
