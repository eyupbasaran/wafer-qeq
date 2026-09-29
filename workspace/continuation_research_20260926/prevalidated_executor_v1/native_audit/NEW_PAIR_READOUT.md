# The sparse executor remains slower in the two-use experiment

The accepted, acknowledged prevalidated pair takes **792,997 dense cycles versus 887,739 sparse cycles** in the common-root interval. Sparse costs 94,742 extra cycles, or **11.9473%**. This is one 3,000-row frame and two fixed inputs, q55 then q48, with one observation per arm.

The improvement over the old checked-policy implementation is substantial engineering progress, but the matched new-policy comparison still favors dense. There is no sparse speedup, SDK comparison result, full-solver result or publication claim here.

## Where the current difference occurs

Every quantity below uses timestamps from root owner 999. These intervals telescope exactly to the primary interval; no timestamps from different PEs are subtracted.

| Common-root component | Dense cycles | Sparse cycles | Sparse minus dense |
| --- | ---: | ---: | ---: |
| BOOT before broadcast through first H entry | 4,537 | 4,562 | +25 |
| H1 distribution interval | 185,476 | 217,433 | +31,957 |
| H1 row computation | 192,991 | 214,258 | +21,267 |
| H1 row completion through H2 entry | 15,975 | 10,130 | -5,845 |
| H2 distribution interval | 185,476 | 217,433 | +31,957 |
| H2 row computation | 192,991 | 214,258 | +21,267 |
| H2 row completion through root DONE | 15,551 | 9,665 | -5,886 |
| **Total** | **792,997** | **887,739** | **+94,742** |

The distribution intervals contribute +63,914 cycles and the row intervals +42,534. Completion/wait intervals offset 11,731 cycles. These are accounting contributions, not isolated causal costs: distribution includes reset/checks and READY synchronization; completion includes waiting for other PEs and collective progress.

The first-H-entry-to-root-DONE span is 788,460 dense versus 883,177 sparse. Measured from completion of SETUP consensus, it is 788,569 versus 883,286. Therefore the current loss persists after setup; it is not a cold-start-only problem.

The primary interval excludes the initial BOOT reduction and the final DONE broadcast delivery tail. The root's excluded final tail is 497 dense and 516 sparse cycles. Host prevalidation, compilation and transfers are outside the device interval.

## All-owner phase observations

Both observed inputs produce identical distribution and row spans on each owner. They are different inputs, not independent timing repetitions.

| Per-H local interval, all 1,000 owners | Dense min / median / max | Sparse min / median / max |
| --- | ---: | ---: |
| Distribution | 185,272 / 185,826 / 186,178 | 182,057 / 199,275.5 / 221,096 |
| Row computation | 182,981 / 194,069 / 204,695 | 203,143 / 215,455 / 227,254 |

The raw row clocks again satisfy exact empirical identities for every owner and both epochs:

- Dense: `154 * local_nonzero_terms + 337` cycles.
- Sparse: `171 * local_nonzero_terms + 337` cycles.

All 4,000 new row observations have zero residual. The same check also passes all 4,000 old observations. Sparse therefore retains the observed 17-cycle-per-term row penalty. This supports investigating the implementation asymmetry; it does not prove the responsible instruction or predict the benefit of an unrun ablation. Per-PE maxima occur on different owners and are not summed into a makespan.

## Comparison with the old checked policy

| Arm | Old checked-policy cycles | New prevalidated-policy cycles | Observed reduction |
| --- | ---: | ---: | ---: |
| Dense | 877,803 | 792,997 | 9.6612% |
| Sparse | 2,084,214 | 887,739 | 57.4065% |

For dense, the entire 84,806-cycle change is before first H entry; all later root components are unchanged. For sparse, startup falls by 936,660 cycles, the two distribution intervals by 203,162 combined, and completion intervals by 56,653 combined. Row computation is unchanged.

This comparison changes the execution/fault-detection policy: the new executor relies on authenticated immutable static data with offline admission, and does not provide the old debug checks' arbitrary post-admission static-corruption detection. The reductions are changed-policy engineering observations, not an identical-fault-model speedup or a causal ablation. The matched new-policy dense/sparse result is the appropriate current decision comparison.

## Decision and evidence

The sparse implementation loses this fixed two-use regime. More reuse is not established as a remedy: sparse also has the larger measured post-setup span. Two fixed input observations do not establish a reuse break-even or a scaling trend. The retained row penalty and distribution cost provide concrete next targets, while a new matched experiment is needed to demonstrate any gain.

`new_pair_cost_review.py` independently decodes receipt-bound raw memcpy words, joins them to the captured aggregates and accepted pair identities, checks same-root clock interleaving, and binds local nonzero counts through exact row pointers and owner tags. It reads existing ACK identities; it performs no connection, SDK invocation or new acceptance operation.

- New accepted pair SHA-256: `c53d7928e659153613aaab822867ed9f63910c5d1a5194b41eee884de9f4cd01`.
- Old accepted pair SHA-256: `531d9aa838cc55084d6e49231c6e4aa9d3e67106cd6f5176925eb5fa4b09025f`.
- Review script SHA-256: `2ea2e44acb13210f264d3bab7cbc69ca56563e42c68ae5ad029150ff7b02a9a5`.
- Machine-readable result: `new-pair-cost-evidence-v1/result.json`, SHA-256 `1d8abfb3abfff194835f7739ea517cfcdc0544cf1ffac4c60a2ae8bb47935973`.
- All-owner arrays: `new-pair-cost-evidence-v1/owner-data.npz`, SHA-256 `eb675967af80c551f56b9bdd7c5ffeb8d3a0e2457339fc58f66f8e375ad136e5`.
- Successful bounded execution: `new-pair-cost-capture-v2`, 0.3509264 seconds wall. The first capture is preserved; its failure was the review script expecting a new per-arm ACK flag absent from the old schema. Both schemas have accepted pair-level ACK joins and exact ACK identities; the correction changes no experiment evidence.

Metric-diagnostics guidance was used to separate exact arithmetic decomposition from causal claims. No figures or broader report were created for this bounded internal review.
