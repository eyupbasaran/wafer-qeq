# Preserved prelaunch qualification repairs

The first proposal qualification terminated with a known audit mismatch on an
extreme synthetic vector. The preceding exact-rational prefix replayer compared
unrounded sums, whereas the unchanged candidate compares binary64 `math.fsum`
results. `check_proposals_v2.py` models those intermediate roundings explicitly;
all 40 synthetic proposal comparisons then passed. Both sources and captures
remain available. This is not evidence of a mismatch on prior accepted QEq data.

A subsequent static review found an exception-class name not exported by the
frozen operator. The branch was not exercised by the first tiny pipeline test.
The original worker and qualifier were copied to `worker_preflight_v1.py` and
`qualify_pipeline_v1.py` before the correction. The active worker catches the
actual `NumericalBreakdown` and floating-point exceptions only around a proposed
gate, records the rejected result and its paid H count, and does not retry.
The v2 pipeline qualifier additionally injects five synthetic gate failures to
exercise that path. Original sources and the v1 passing receipt remain preserved.
No real-case correction was run during either preparation repair.
