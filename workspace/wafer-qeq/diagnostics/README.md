# Diagnostic utilities

This directory contains local debugging utilities, not canonical scientific
evidence.

- `diagnose_m3_v3_capture.py` creates explicitly unvalidated, untimed failure
  diagnostics for a supplied M3 capture.
- `trace_m3_host_residuals.py` traces selected host-solver statements and is
  maintenance-sensitive because its trace points are source line numbers.

Generated JUnit output and the redundant amendment-3 host-qualification copy
are ignored. The canonical qualification record is
`experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_HOST_QUALIFICATION.json`.
Any diagnostic output promoted to evidence must instead be moved to a
canonical evidence location, made portable, hash-bound, and covered by an
independent replay test.
