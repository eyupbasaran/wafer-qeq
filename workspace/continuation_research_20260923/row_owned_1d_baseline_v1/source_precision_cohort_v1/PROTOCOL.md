# Remaining-frame source precision sensitivity

This post-hoc diagnostic freezes all nine existing seed0 endpoints from frames
1004,1010,1016, including all capped/rejected ordinary cases. Frame998's prior
diagnostic is retained by hash and is not rerun. No new candidate trajectory runs.
Every source-H64/chi64 input must cast exactly to that frame's preserved H32/chi32.
All prior represented-H32 endpoint metrics replay before the first factorization.

The unchanged reference helper runs one auxiliary two-RHS LU and one KKT LU per
frame: six factorizations, six solve calls and nine RHS total. These independent
formulations share SuperLU and are not independent numerical implementations.
All existing reference residual/agreement/neutrality gates remain unchanged.
Full reference arrays and signed charge-error components are saved per frame.

Each endpoint is evaluated under both models with residual1e-6, charge-error1e-6
and scaled-neutrality2^-24. Earlier outcomes cannot be reclassified retroactively.
One180-second outer watchdog,160-second cooperative bound, admission before
06:56UTC and hard end07:00UTC apply on2026-09-23; no retry. This tests numerical
representation sensitivity of previously used chemistry, with no native or
performance claim and no selection of the best iterate or successful case.
