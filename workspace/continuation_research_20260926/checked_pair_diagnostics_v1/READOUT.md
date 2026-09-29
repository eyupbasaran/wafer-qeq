# A uniform sparse row penalty in the old checked pair

The complete old pair was re-audited locally before this diagnostic: exact
numerical outputs, status, clocks, compiled-source identities, closed runtime
inventories and actual acknowledgements still pass. Its common-root result is
unchanged: dense877,803 versus sparse2,084,214 cycles. No new VM experiment is
included here.

The sparse row phase is slower on all1,000 matched owners. An exploratory exact
integer check finds, for every owner and both observed inputs:

| Observed local row interval | Exact empirical cycles |
| --- | ---: |
| Dense | 154 × local nonzero terms +337 |
| Sparse | 171 × local nonzero terms +337 |

All4,000 row observations have zero residual to these identities. The median
sparse/dense row ratio is1.11020. At owner999 the extra row work sums to42,534
cycles over two H calls. These equations describe this observed pair; they are
not a universal machine model or proof of which instruction causes the penalty.

The source accessor differs: dense loads f32 storage, while sparse loads a u32
word and bitcasts its value. This motivates the separate, one-function typed
pointer-view ablation in `../typed_vector_view_v1`. It remains uncompiled and
unqualified. Code placement and compiler lowering are also possible mechanisms.

## Where the old root-local difference occurs

Same-owner timestamp intervals telescope exactly; the following deltas sum to
1,206,428 cycles. The common-root primary delta is1,206,411 because the two
brackets have different start/end scopes. Do not conflate them.

| Root-local phase | Sparse minus dense cycles |
| --- | ---: |
| Setup through first H entry | 851,876 |
| H1 distribution | 133,538 |
| H1 rows | 21,267 |
| H1 completion | 22,482 |
| H2 distribution | 133,538 |
| H2 rows | 21,267 |
| H2 completion | 22,460 |

The row fix alone could not rescue the old result. Its purpose is to test an
avoidable implementation asymmetry after the separately running prevalidated
pair addresses setup/copy overhead.

## Distribution is coupled to the schedule

Dense mean distribution spans range185,272–186,178 cycles across owners;
sparse spans250,504–347,483. Sparse distribution has negative descriptive
Pearson associations with total descriptors(−0.523), planned incoming words
(−0.702) and planned outgoing words(−0.680). Compact extent has a weaker positive
association(+0.217). All preselected Pearson/Spearman cuts are retained in
`result-v1/result.json`, including coordinates and term counts.

These associations do not support the simple claim that the PE handling the
most words is necessarily the slowest. They do not establish a cause: PEs are
coupled, schedule waiting is included, and descriptor/word counts are correlated
structural features. No p-values, independent-sample interpretation or network-
only timing claim is made. The two different vectors are not repeated trials.

## Reproduction

`diagnose.py` is the bounded Python diagnostic record. `capture-v1` records its
successful execution; `result-v1` retains source hashes, the identical replayed
pair audit, all1,000-owner data and complete selected summaries/correlations.
`row_affine_probe.py`, `row-affine-capture-v1` and `row-affine-result-v1.json`
independently verify the exact observed integer identities from the saved data.
No plot or notebook was required for this bounded internal source diagnostic.
