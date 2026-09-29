# Next falsifiers, not claimed contributions

## Strengthened conventional baseline

The centered auxiliary development cohort passed independent saved replay on frames 1, 7 and 15. It needs 50/51/51 paired H traversals and 119/121/121 mathematical SUM phases. The retained projected residual-update solver needs 55/55/58 H traversals and 193/193/208 mathematical SUM phases. These are different-width operations. They do not establish a device ranking. The centered cohort's canonical audit identity is `d2c82b62657b5baf94fb21064db09dfc03ccc9cd04dc922cd48265c6a7c74002`.

A projected-formulation advantage must survive comparison with this baseline, method-owned warm starts, and ordinary code-size/memory improvements. It cannot rest on comparing one scalar H product to two separately executed uncentered products.

## Code footprint is currently a major confounder

Authenticated CHO105 compute-image ranges from existing `memory.json` records:

| Implementation | Compute .text bytes | Compute data/bss bytes | Low static memory end |
| --- | ---: | ---: | ---: |
| Strict projected ABI5 | 22,580–23,816 | 2,790–2,848 | 26,400–27,696 |
| Residual-update ABI6 | 22,048–23,236 | 2,790–2,848 | 25,872–27,120 |
| Paired operator ABI7 | 14,936–15,752 | 2,972–3,000 | 18,944–19,792 |
| Complete paired auxiliary ABI8 | 38,388–39,264 | 3,984–4,020 | 43,408–44,320 |

Each row uses the 35 `bin/*.elf` compute images, excluding SDK support images. Data includes .data.lo, .data and .bss; total low-memory end also includes task tables and alignment. These are allocated static sections, not measured dynamic peaks. The full paired solver's extra memory is predominantly compiled code. A one-token outlining experiment is being prepared; a failure or improvement of this compiler output is not a fundamental feasibility boundary for the numerical formulation.

## Physical relevance of accuracy gates remains open

Our fixed dimensionless stationarity and charge-error gates support numerical comparisons. They do not by themselves establish the charge tolerance required for useful ReaxFF forces or stable dynamics. Do not describe a failed 5e-7 stationarity screen as physical failure, or compensation as physically necessary, without force/energy/trajectory evidence.

The iQEq paper explicitly studies tolerance-dependent charge and force errors and validates dynamics. Its Gaussian/Ewald/4G-HDNNP model differs from the present tapered ReaxFF matrix; its tolerances cannot be transferred directly. Source: https://arxiv.org/html/2502.07907v2, sections II.2 and III.2.

Current LAMMPS documentation also describes parallel S/T solves and a matrix-free Kokkos option trading recomputation for matrix memory. These are existing techniques, not prospective novelty here. Source: https://docs.lammps.org/fix_qeq_reaxff.html.

After the native baseline comparison, a useful bounded local study is to evaluate original-model energy/force sensitivity at fixed, preregistered accuracy levels. Keep existing strict gates and results unchanged; do not lower a threshold retrospectively to turn a failure into a success. Energy-only agreement would not validate forces or trajectories.

## Related work boundary

The 2026 CS-3 sparse-kernel study uses streamed sparse coefficients and wide dense feature matrices; its memory/performance results are relevant but are not a measured comparison to our resident two-RHS complete QEq solve. The existing large Cerebras molecular-dynamics demonstrations use EAM. Absence of QEq from those papers is not proof that no QEq implementation exists elsewhere.

Sources: https://arxiv.org/html/2604.27985v1 and https://arxiv.org/abs/2405.07898.
