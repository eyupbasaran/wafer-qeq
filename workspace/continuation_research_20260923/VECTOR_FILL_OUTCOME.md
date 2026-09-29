# Vectorized fill: measured engineering improvement

The completed 3,000-row one-H diagnostic preserved all 3,000 output words bitwise.
It changes only dense replicated-vector zero initialization to the SDK vector
move operation. The matrix, ownership, arithmetic order, input q55 and profile
boundaries are unchanged.

| Interval | Baseline cycles | Candidate cycles | Reduction |
| --- | ---: | ---: | ---: |
| Fixed baseline-slowest PE, full local interval | 446,757 | 357,475 | 19.984466% |
| Root, full local interval | 446,440 | 357,158 | 19.998656% |
| Root READY-to-DONE subinterval | 341,317 | 252,035 | 26.158088% |

The full interval starts before input/matrix validation and ends at the completed
DONE callback entry. The shorter READY-to-DONE interval excludes earlier checks.
It must not replace the full interval when evaluating the predeclared 20% target.
Both full-interval comparisons narrowly miss that target. This does not erase the
real engineering gain, and the cutoff was not changed after observing it.

Median fill/insertion phase cost fell from 90,144 to 863 cycles. The matrix scan,
replica validation and arithmetic phase medians are unchanged. All 1,000 matched
PE local-duration reductions lie between 19.984466% and 19.998656%. Maximum local
duration is not asserted to be globally aligned makespan.

This is one instrumented SDK-simulator operator pair, not a complete accepted
QEq solve, a physical-wafer result, a repeatability study, or novel numerical
method. The input checkpoint itself had passed its independent quality test,
but the naive-H screening metric failed in both arms; the result remains a
diagnostic and does not promote the naive metric to a valid stopping rule.

Evidence:

- Candidate runtime receipt: `606797125da13233047bd8bac25f156ee0db6786811bd460784dff47bc99c1f6`.
- Candidate independent audit: `fe91d46d2d01cae126c77bbaa47876a47573e8eceb18913ab960202040efb5af`.
- Matched comparison: `24dbd9c36ad8c434a8c13d438c21b5e30b209b4014515d9346c6db4acbd49c43`, at `row_owned_1d_baseline_v1/vector_fill_runtime_v2/comparison-v1.json`.

All 1,081 returned files were preserved and the exact receipt acknowledged.
The completion-triggered shutdown countdown was cancelled and verified disabled.
The VM remained running for the next authorized full-solver operation.
