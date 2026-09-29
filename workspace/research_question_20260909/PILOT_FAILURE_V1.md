# Polynomial pilot v1 serialization failure

The first local CPU run completed its numerical loops but failed while writing
JSON. The causal spectral interval becomes nonpositive; the rejected cold-start
arm returns zero auxiliary values. Charge reconstruction then produced NaN from
0/0, which the strict JSON writer refused. This was not a remote operation.

The incomplete `polynomial_results_v1.json` and original
`polynomial_pilot_v1_failed.py` are retained. Original script SHA-256:
`3d80112a0c6ca49cb3cb94bd6110629ea4deea2cb3dff27fdc79b66f08c25745`.

Version 2 changes only representation of undefined metrics: null with failed
gates, plus serialization before exclusive output creation. It does not relax
spectral bounds, solve tolerances, recurrence, or acceptance thresholds. The
nonpositive interval remains a rejected arm; no fallback is silently substituted.
