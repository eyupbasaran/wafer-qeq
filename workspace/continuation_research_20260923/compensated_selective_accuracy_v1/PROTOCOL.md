# Selective compensation host ablation

Freeze four local/owner accumulation pairs before execution: naive/naive,
naive/Neumaier (owner-only), Neumaier/naive (local-only), and
Neumaier/Neumaier. Reuse the exact pinned compensation_local_v1/model.py
functions, matrix loader, saved q48/q54/q55 and unchanged numerical auditor.

For each pair use increasing/decreasing local column order crossed with
increasing/decreasing owner-block order: 48 modeled products in total.
Each local partial is rounded to one FP32 word before owner merging. There
is no correction sideband. All arithmetic and reference thresholds stay fixed.

The primary question is whether owner-only compensation passes the 5e-7
projected product-error budget for all 12 fixed input/order cases. Retain all
individual metrics and the q55 host residual proxy; do not replace this with
a native acceptance claim. The modeled orders do not emulate north/south
splitting, actual message arrival order or compiler lowering.

Use one bounded 120-second local execution after compact unit tests. Save the
protocol/source/input identities, term-accounting hash, all output arrays and
the complete unchanged audits in one exclusive result directory. No network,
compiler, SDK invocation or modification of earlier evidence is permitted.
