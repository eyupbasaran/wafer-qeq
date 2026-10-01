# Fixed charge vector neutrality decisions

This diagnostic tests whether six explicitly defined reductions classify the same
saved FP32 charge vectors differently at the unchanged neutrality threshold
2^-24. It is not a new QEq solve, a correction of charge vectors, or a retrospective
change to the acceptance status of earlier experiments.

The population is all 420 uncorrected repetition-zero endpoints from the frozen
five-case controller release qualification. Those endpoints were already exposed
in earlier studies. A separate synthetic suite tests exact boundary decisions,
cancellation, signed zero, subnormal values, overflow and nonfinite rejection.
Synthetic witnesses are not a representative estimate of chemical failure rates.

See PROTOCOL.md for numerical definitions and bounds. All outputs use exclusive
new paths. The old candidate, numerical contracts and evidence remain unchanged.
