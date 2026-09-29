# Standard strength-grouping falsification control

Date: 2026-09-09. Completed CPU FP64 check on the same water3000 reconstruction candidate. No device experiment or chemistry qualification. Runtime: approximately 1.28 seconds.

## Defined control

Each six-row group starts at the lowest unassigned input index. Repeatedly add the unassigned row with largest sum of `abs(H_ij)/sqrt(H_ii H_jj)` to the current group, breaking ties by input index. All groups have six rows. Optionally order the completed groups by a periodic-centroid Morton key, without changing their members or internal order. This is a simple standard heuristic baseline, not a new partitioning method and not molecule identification.

## Main result

All configurations below have 500 logical owners and six rows per owner; numerical preconditioner blocks also have six rows.

| Ordering/grouping | Iterations, -chi | Iterations, ones | Total unique remote inputs | Worst-owner unique remote inputs | Maximum matrix/factor/two-RHS-halo bytes |
|---|---:|---:|---:|---:|---:|
| Identity | 31 | 24 | 484,112 | 1,616 | 28,082 |
| Atom-coordinate Morton | 37 | 27 | 344,507 | 1,072 | 23,892 |
| Strength-greedy groups | 28 | 21 | 293,046 | 1,288 | 25,638 |

The standard strength-grouping control improves both iteration counts and aggregate halo relative to both naive orderings. Therefore the earlier numerical/locality conflict is **not sufficient evidence that a complicated adaptive overlap policy is needed**. A competent simple baseline removes much of it.

The result is not universal dominance: Morton still has a smaller maximum owner halo and memory footprint. These bottleneck metrics may matter more than aggregate halo on device. No cycle or latency conclusion follows.

Reordering the completed strength groups by their periodic centroid leaves the blocks, iteration counts, and halo sets unchanged. It reduces a unicast Manhattan word-hop proxy on a 25-by-20 owner grid from 4,313,797 to 3,766,720. This proxy assumes a separate copy per remote value; it is not an actual routing/multicast schedule or measured traffic.

At the tighter `1e-8` relative residual threshold, strength block-6 requires (44, 37) iterations, versus identity block-6 (48, 41) and atom-Morton block-6 (55, 45). Every reported true residual passes. All local matrices and inverse actions pass positive-eigenvalue and Cholesky checks.

## Interpretation for the research question

A publishable method would need to beat this control, weighted partitioning, and tuned Schwarz on full-solve costs with the same memory/resource budget. The pilot supports investigating this design space, but weakens a narrative based solely on a conflict between identity and Morton orderings. Do not present the standard control's gain as our novel research contribution.

Source and evidence: `run_strength_control.py`, `strength_control_results_v1.json`. Earlier identity/Morton values are preserved in `results_v1.json` and their independent action checks in `independent_check_v1.json`. Memory estimates omit code, runtime, routing state, local solver vectors, alignment, and scratch; none is a device fit certificate.
