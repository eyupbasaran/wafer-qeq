# Saved host cost accounting

Start with [the result](RESULT.md). It explains where the recorded solve-time
savings are offset in the original total-method measurement and why the
favorable CHO repetition cannot establish isolated algorithmic speedup.
This is a retrospective contribution to the technical case study, not a new
timing experiment or a publication-ready method.

The [protocol](PROTOCOL.md) preserves the original metric and populations.
[analyze.py](analyze.py) reconstructs all 648 original record costs using only
the Python standard library. [audit.py](audit.py) separately checks them using
Decimal arithmetic. [test_analyze.py](test_analyze.py) has six synthetic checks.

From the catalog repository root, use fresh output directories:

```text
python -B workspace/host_cost_diagnostic_20260930_v1/test_analyze.py
python -B workspace/host_cost_diagnostic_20260930_v1/analyze.py --output new-cost-accounting
python -B workspace/host_cost_diagnostic_20260930_v1/audit.py --output new-cost-audit
```

The audit deliberately pins the preserved `analysis-v1/result.json` as its
target. A newly generated analysis has a different timestamp; comparing it
requires an explicit separately reviewed result identity, not silently
replacing that historical pin. The analysis reads existing JSON records and
source hashes from the repository's `workspace/` tree. No large arrays, SDK,
VM, NumPy or SciPy are used. No original launcher is called. Original recorded
timings are evidence, not new measurements performed by these commands.

See the capture directories for the actual one-child bounded executions.
Their wall times measure the **accounting scripts**, not QEq performance.
The source inventory is embedded in the analysis result; it includes the
original totals, acceptance report, protocol, intent and candidate source.
Private fixture/source redistribution constraints remain unchanged.
