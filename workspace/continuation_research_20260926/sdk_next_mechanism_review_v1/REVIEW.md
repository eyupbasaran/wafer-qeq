# Next mechanism: accepted solver time, selective accuracy, and memory reality

Date: 2026-09-26. Local read-only review of retained sources and closed evidence. No compiler, SDK, simulator, SSH, scientific solve, or current SDK runtime outcome was executed/read for this review. Recommendations below are prospective.

## Decision

The most promising next experiment is a **resident cold QEq solve with ordinary search-direction products (Hp) and compensated explicit-residual products (Hq), compared with an all-compensated solve under the same policy**. The missing result is native end-to-end time to an independently accepted charge vector. Another saved-vector SpMV accuracy demonstration would add little.

This is a plausible research direction, not a publishable result yet. Selective accuracy, reliable residual updates, compensation, and collective packing all have substantial prior art. A contribution would require a demonstrated accuracy/communication/resource tradeoff on this architecture, several meaningful systems, matched accepted baselines, and honest simulator-only scope.

## What the evidence already establishes

- The current matched checked-Neumaier two-H pair reports dense 792,997 and sparse 887,739 cold-plus-two-H cycles. It has identical checked output and one observation per arm; it does not measure solver time. Sparse is about 11.9% slower in this particular interval. (`prevalidated_executor_v1/native_audit/matched-native-pair-v1.json`.)
- The September 23 matched ordinary/parallel-compensated SDK q55 pair costs 242,147 / 345,282 cycles. Compensation adds 42.59% in that wrapper interval and changes the residual proxy from 7.6348e-7 to 4.1074e-7. Those numbers cannot be divided into the new two-H interval to claim a cross-wrapper speedup. (`../continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/RESULT.md`.)
- A retained host full-row P2 ablation already accepted both ordinary-Hp/Neumaier-Hq and all-Neumaier after 52 updates, 57 H calls, and 559 SUM calls. Only 5 of the 57 products needed compensation in the selective arm. This establishes host plausibility on one case, not native equivalence or speed. (`../continuation_research_20260923/row_owned_1d_baseline_v1/full_p2_arithmetic_ablation_v1/RESULT.md`.)
- Ordinary is not universally inadequate: a separately frozen 1e-6 online policy already produced accepted host ordinary solutions with unchanged independent endpoint gates. Do not compare a capped ordinary run with an accepted compensated run and call the H-count ratio a speedup. (`../continuation_research_20260923/stop_policy_sensitivity_v1/RESULT.md`.)
- No accepted full 3,000-row native solve is established by these records. The current source-only resident candidate uses Neumaier for both logical H modes. Its source existence is not runtime evidence. (`resident_integration_v1/PROTOCOL.md` and `candidate-v2/dense/source/kernel.csl`.)

## 1. Selective-accuracy resident solve: first research experiment

**Change.** Retain the constrained-Jacobi recurrence, two-pass projections, checkpoint period 16, initial state, endpoint gates, partition, and input matrix. Change only Hp arithmetic to ordinary summation; retain accurate Hq. Compare against all-compensated under the identical fixed online policy. Include an accepted ordinary baseline under a clearly declared policy when assessing practical time-to-quality. If different online policies are compared, label this as a policy comparison; do not present it as a pure arithmetic ablation.

**Native path.** Prefer the already working checked dense transport for the first resident integration. Its current matched interval is faster than checked sparse. This is a pragmatic starting point on this matrix, not a claim about dense transport at scale. The SDK alternative must use the previously tested parallel compensated path when accurate Hq is required. Its retained `h_mode=1` canonical Kahan branch is a serial eastward sum/correction carry, and should not be treated as the inexpensive parallel checkpoint implementation.

**Go/no-go.** Require every compute image to fit the existing memory/reserve rule, clean resident completion, independently accepted final residual/charge/neutrality, and complete initial-to-returned-vector cycles. An engineering pilot with a few updates may de-risk integration; it is not a solver result. Continue as an optimization only if selective arithmetic lowers accepted solve cycles against all-compensated without unexplained endpoint/count failures. Then test multiple matrix sizes/structures and held-out frames, and compare against an ordinary arm that actually returns an accepted vector. If both policies accept ordinary just as quickly, the compensation-centered research case weakens.

**Confounds.** Floating-point Hp changes may change iteration counts, not merely cost per H. The host 52/57 counts are not forecasts. Matrix ordering, transport, online threshold, residual replacement, and timestamp boundaries must remain explicit. Full native solves can be much more expensive in simulator wall time than two-H probes; reserve the real full-solve budget instead of tightening a timeout to obtain a partial result.

## 2. Co-pack independent scalars: a low-risk synchronization ablation

This is different from the already tested single-pass projection simplification. Keep both projection passes and all arithmetic dependencies. The current resident controller performs separate collectives for quantities that are already locally available together:

1. After Hp, phases 8 and 9 separately reduce unprojected p·v and sum(v). Pack those two scalars with the existing census/error fields; retain the projected p·v computation at phase 10.
2. After explicit residual construction, phases 24–26 separately reduce r·r, sum(q), and sum(abs(q)). Pack these three scalars, retaining the subsequent norm/ratio calculations and final error consensus before the stopping branch.

This saves one collective per update and two per checkpoint in this controller, without using cancellation-prone identities such as sum(v²) - sum(v)²/N. Using the old host selective arm's counts only as an illustration gives 52 + 2×5 = 62 fewer calls out of 559, approximately 11.1%. It does **not** predict an 11.1% solve-time gain, and it is not yet a measured current-controller count.

**Go/no-go.** First verify that the collective implementation preserves each scalar's reduction order and that earlier local error detection cannot bypass the existing fatal consensus. Require scalar/endpoint agreement on a matched resident pilot and unchanged dependency order; measure the actual collective fraction. Proceed only if saved synchronization pays for wider packets/control code and produces a measurable accepted-solve improvement. If collectives occupy 10% of solver cycles, even an ideal 11.1% reduction in their cost is only about a 1.1% whole-solve saving. Do not spend a campaign on this branch without a favorable profile.

**Novelty.** Scalar packing is standard communication amortization. Its value here would be an explanatory solver-level ablation, not a new allreduce. Avoid combining it with single-pass projection in the first comparison.

## 3. Memory engineering: prerequisite, not a separate research claim

The current SDK bridge maximum is reported as 45,488 B. At a 49,152 B capacity that leaves 3,664 B, or 2,640 B beyond a 1,024 B reserve, before adding a resident controller. Current epoch-history arrays account for only about 712 B/PE. Their removal alone does not address the earlier resident integration's principal cost.

The retained ABI4 failure gives the clearest diagnosis: owner 0 gained 10,024 B of `.text` but only about 364 B of declared pilot storage; `barrier_done` grew from 3,172 to 10,212 B. Only one retained ELF supported that diagnosis, so it was not a full-grid memory bound. Diagnostic reduction is useful, but cannot justify a fit prediction. (`../continuation_research_20260923/resident_compensated_probe_v1/LINK_MEMORY_DIAGNOSIS.md`.)

Ordinary-only specialization is grounded engineering: September 15 removal of the unused canonical Kahan mode saved 4,924–5,060 raw bytes on selected PEs, but still failed fit then. Reuse that source ancestry if building a specialized bridge; do not rediscover it as a new idea or subtract historical raw-section deltas from today's linked maximum. A mixed-accuracy solver would subsequently add an accurate path, so ordinary-only headroom is not its final memory budget. (`../continuation_research_20260915/ordinary_specialization_v1/AFTER_GROWTH.md`.)

Blind `noinline` is exhausted: reduce outlining saved about 192 B, add/mul about 1.9 KB, sum/dot about 1.1 KB, and a shared arithmetic engine about 1.45–1.70 KB in earlier variants, without a qualified full-grid fit. The next architectural target is the expanded resident phase callback: a compact shared phase/data-driven controller with bounded live state, measured emitted-code attribution, and a lean production evidence ABI. This may still fail because of compiler lowering and callback/task constraints. Preserve a separately frozen diagnostic build and enough production endpoint/lifecycle evidence to validate execution.

**Go/no-go.** One explained local source design, followed by one full-grid compile and section/symbol comparison when a new window is available. Demand every PE's fit and reserve, not owner 0 or a sample. If controller code still dominates or the compiler expands the same paths, stop this branch and use the simpler row-owned resident transport. No memory fit or speed improvement is claimed by this review.

## Experiments not to repeat as new work

- Owner-only and local-only compensation already failed the fixed host screen; both levels were needed in that model.
- Residual fusion changed the saved q55 proxy by only about 2.1%, too little to prioritize.
- Single-pass inner projection already reduced host SUM counts by 18.8% over four temporally correlated frames; the missing evidence is native time/quality, not another identical host screen.
- Previous-charge warm starts already exist. Their value must be measured against matched cold solves, and they are standard QEq practice rather than a new research question.
- The q55/q48 frozen numerical gate accepts swapped outputs. Two calls are observed through source/input/history/native counts; numerical epoch identity remains unproven. A future separated-vector reset test is a distinct validation need, not a performance finding.

## Prior-art boundary

Inexact Krylov products and varying accuracy are established: [Simoncini and Szyld, 2003](https://epubs.siam.org/doi/10.1137/S1064827502406415). Higher-accuracy residuals combined with cheaper correction work are also established: [Carson and Higham, 2018](https://epubs.siam.org/doi/10.1137/17M1140819). These analyses do not certify this FP32 projected-PCG implementation. Compensated sums themselves are established: [Ogita, Rump and Oishi, 2005](https://doi.org/10.1137/030601818). The [Cerebras SDK examples](https://github.com/Cerebras/sdk-examples) already contain sparse matrix-vector multiplication and iterative solvers.

The defensible research question is therefore: **Under PE memory constraints, when does selective accurate residual evaluation reduce measured time to an accepted QEq solution, and how does that boundary change with matrix structure, mapping, and stopping policy?** A single small-matrix speed result or a failed ordinary endpoint is insufficient. The first accepted full native solve is the next substantive milestone; publishability remains open.
