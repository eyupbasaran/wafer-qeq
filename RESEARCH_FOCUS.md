# Focus: ABI30 selective accumulation

This branch separates the replicated CHO105 policy comparison from the accepted
large cold solve. It shares the evidence catalog, with no new scientific run.

Both policies use FP32 storage/arithmetic. Selective accumulation changes where
compensated summation is used; it is not a half/single/double implementation.

Two matched accurate ABI30 runs and two selective ABI30 runs independently passed
their gates and repeated their respective readbacks/cycles. Selective: 3,492,173
cycles; matched accurate ABI30: 3,714,513. Against the best preserved accurate
ABI29 control (3,708,288), the saving is 5.827891%. This is case-specific and is
not a 3000-row selective result, broad robustness claim or publication guarantee.

Primary original report:
`continuation_research_20260928/selective_accumulation_review_v1/POLICY1_REPLICATION_CUSTODY_AND_FINAL_COMPARISON_V1.md`.
Find its preserved Git path using `tools/find_evidence.py` if needed.
The original follow-up resource threshold is not a publication criterion.
