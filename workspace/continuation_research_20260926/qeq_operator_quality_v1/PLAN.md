# Secondary QEq product-quality diagnostic

This diagnostic reuses the September 23 residual-risk screen, without changing
its thresholds, matrix, charge checkpoints or FP64 reference. It is chosen after
the new dense run completed and while sparse is still active. It is a secondary
diagnostic, not a retrospectively declared primary success criterion.

For each terminal two-H capture, recover q55 then q48 and both products in
original coordinates. Verify the captured inputs equal the fixed CPU checkpoint
words. Feed the products in seed-0 order to the unchanged screen_numerics.py.
Report the true residual of the supplied charge, the host-FP64 residual proxy
using captured Hq, projected and unprojected product errors, and the existing
5e-7 online/product-error and 1e-6 endpoint gates. No native solver iterate or
stopping decision is inferred from this calculation.

The geometric dense/sparse arms use scalar Neumaier. The SDK arm uses ordinary
block/owner accumulation. The primary exact operator checks remain separate.
A gamma117 pass can coexist with a QEq residual-risk screen rejection. A faster
operator with inadequate product accuracy cannot establish a faster accepted
QEq solve. Conversely, a screen pass alone does not qualify a complete solve.

Only closed, receipt-bound terminal captures are read. Full runtime/source/ELF,
raw protocol and actual ACK verification remain in the separate native auditors.
The diagnostic never manufactures those proofs and never accesses the VM.
No threshold or input will be adjusted after seeing these secondary results.
