# M1 results: distributed frame-zero QEq solve

## Outcome

The exact LAMMPS-exported 105-atom CHO frame-zero operator, rounded to f32 for
the PE solve, compiled for WSE-3 and passed two separate deterministic
Cerebras SDK 2.10.0 Fabric Simulator replications on 2026-07-19. One atom and
one sparse Hessian row were resident on each PE of a 15 x 7 rectangle. Both
auxiliary systems started from the source-exported zero predictors; no
converged source vector was used as an initial guess.

The canonical result records are
[M1_ONE_UPDATE_RESULT.json](M1_ONE_UPDATE_RESULT.json) and
[M1_FULL_RESULT.json](M1_FULL_RESULT.json). The two runs of each mode emitted
identical numerical records.

| Result | One update | Full solve |
|---|---:|---:|
| Synchronized PCG updates | 1 diagnostic | 43 |
| Per-RHS stop updates | 1 / 1 diagnostic | 41 / 43 |
| Fresh-residual replacements | 0 / 0 | 6 / 7 |
| Timestamped simulated PE cycles | 46,464 | 1,185,126 |
| Completion / RHS / Q statuses | diagnostic / 7,7 / 5 | full / 0,0 / 0 |

The full measured region is 25.5063 times the one-update diagnostic region,
but this ratio is not an iteration cost: it also includes initialization,
seven reliable-refresh events, final residual reconstruction, charge
reconstruction, and charge validation.

An audit of the frozen state machine counts 233 timed allreduce calls carrying
11,563 f32 lanes. Inspection of the vendored module gives 1,154 data-link
traversals per payload lane: 735 for row reduction, 315 for column reduction,
and 104 for broadcast. The full region therefore carries 13,343,702 routed
f32 payload word-hops, or 53,374,808 byte-hops, excluding control and teardown
traffic. The 52 packed full-vector collectives contribute 10,920 lanes,
12,601,680 word-hops, and 94.439% of that payload traffic; scalar collectives
contribute the remaining 643 lanes. An ideal reduce-plus-broadcast tree would
use 208 traversals per lane, so the current module routes 5.548x that payload
lower bound. The one-update diagnostic carries 444 lanes and 512,376 routed
word-hops. Its full-solve lane/word-hop ratio is 26.0428x, compared with the
observed simulator-cycle ratio of 25.5063x. This is a descriptive source audit,
not a bandwidth or causality claim.

## Independent correctness gates

The host rebuilt the f32 operator from the checksummed sparse evidence and did
not trust device-reported residuals or charges as their own proof. It checked
fresh `b-Hx`, the requested mixed tolerance, `q=s-lambda*t`, neutrality, the
source charges, and a dense FP64 KKT oracle of the exact f32-rounded problem.

| Gate | Observed | Declared maximum |
|---|---:|---:|
| Maximum charge error versus f32-rounded KKT | `7.674037730431849e-05 e` | `1.0e-4 e` |
| Maximum charge error versus LAMMPS source | `7.68850794398146e-05 e` | `1.0e-4 e` |
| Charge RMSE versus f32-rounded KKT | `2.1040681647341265e-05 e` | diagnostic only |
| Neutrality error | `1.4193356037139893e-06 e` | `2.0e-5 e` |
| Stationarity infinity norm | `2.0954688978847003e-04 eV/e` | `5.0e-4 eV/e` |
| Scaled KKT backward error | `3.8728693994185786e-06` | `5.0e-6` |
| Energy error versus f32-rounded KKT | `9.054556229681765e-06 eV` | `2.0e-4 eV` |
| Dipole error norm versus f32-rounded KKT | `4.275792864065476e-04 e Angstrom` | `5.0e-4 e Angstrom` |
| Maximum charge difference versus ordered-f32 PCG host | `7.003545761108398e-07 e` | comparison only |

Fresh squared residuals were
`[3.827890395768918e-07, 9.209529139297956e-09]`, compared with requested
squared thresholds
`[4.00518644028125e-07, 1.0520504467592673e-08]`. The ratios were 0.955733 and
0.875389, so both systems passed the mathematical threshold itself.

The final device multiplier was `-6.344104290008545`; the reduced charge sum
was `1.4901161193847656e-06 e`. All 105 PEs reported the same global metrics
and statuses.

## One-update audit

Before the long solve, M1 executed exactly one distributed PCG update and
returned every local `x`, `r`, `p_next`, and `Ap`, plus 12 replicated recurrence
scalars. The two frozen-binary executions were identical:

```text
rho       = [255.94638061523438, 6.9310622215271]
pHp       = [1397.2860107421875, 42.4516716003418]
alpha     = [0.18317393958568573, 0.16326947510242462]
r2        = [786.75732421875, 10.601678848266602]
rho_new   = [47.238075256347656, 0.6367943286895752]
beta      = [0.18456238508224487, 0.09187543392181396]
```

The device/host differences were bounded by the declared contraction/order
tolerance; all returned local vectors also passed. This diagnostic isolates
the matrix traversal, packed reductions, recurrence update, and callback phase
ordering from long-run convergence.

## Exact payload, source, and build

- Dataset: `lammps-reaxff-cho105-exact-v1`, source timestep 0.
- Chemistry payload SHA-256:
  `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83`.
- Source-evidence SHA-256:
  `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74`.
- Dataset manifest SHA-256:
  `2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b`.
- SDK container:
  `sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif`.
- Target and rectangle: `--arch=wse3`, 22 x 9 fabric, 15 x 7 program
  rectangle at offset `(4,1)`.
- Compile parameters: `N=105`, `MAX_DEGREE=66`, `REPLACE_INTERVAL=8`,
  `REDUCE_COLOR_ID=8`.

| File or artifact | SHA-256 |
|---|---|
| `pe_m1.csl` | `239ddc7ea27502368bb17c9ebb9c92ba95996dcf8f3d2cd2a400ca2fe3afa55c` |
| `layout_m1.csl` | `f8712640d1b78d7c5e027eb2fcb9a9cf43efa188afee1a34f8bc1a4a02aea5c8` |
| `commands_m1.sh` | `9dc003e3103e40b7d235431507dabb0c792fbd77390332bd286fa61ef002a739` |
| `run_m1.py` | `f2fab36e8c6a63e5c6d0ddf02c2bee356f7c3eafcd78f77dd270472c423f4956` |
| `m1_reference.py` | `2f0f1cd4dc8e0fc4bb182112d39daae793ec4dcdb1c2474fde12d95d9a75c7dd` |
| Compiled `out.json` | `7aa924f3f66017a0443ca0c13f213a1d10e3a96e48d13f6e879d5d9a9c2ef384` |
| Complete compiled-tree fingerprint | `61477984b828c91e03c0dc75b547150859e6b0b080e9838ec36089c9f04be487` |
| One-update result JSON | `eed6833603bc5c701c0c7f41cc67f4dfc029a0fb995d0c4bc85e4f92a31fb820` |
| Full result JSON | `00c3663a0005f1d48f65e982637b33cc0e405c52d76c296fddc1a484dc96fe22` |
| Supplemental provenance JSON | `734c3db1bb03dbb2e31fd86a37281fb2d509fcac9f8c0c8a01df78a7a8a0df2a` |

The full compiled artifact tree is retained under the ignored local
`results/m1-build-final` directory. The compact result JSON does not embed the
returned full vectors, artifact hashes, or an SDK image digest; preservation
of the ignored raw artifacts and this external identity table is therefore
required for the present audit trail. `M1_PROVENANCE.json` additionally pins
the preprocessor, vendored allreduce sources, SDK image digest, compiler-tree
fingerprint method, and raw replication hashes. It deliberately records the
missing repository commit, license, and archive destination as blockers rather
than claiming complete provenance.

## Replication audit

Raw simulator artifacts are retained under ignored `results/` directories.
These are two separate replications of the same deterministic binary,
configuration, and simulator seed, not statistically independent trials.

| Mode / artifact | Run A SHA-256 | Run B SHA-256 |
|---|---|---|
| One-update `simconfig.json` | `ac8861b1a0ab97042fb33484d83a4d3ef124877e9bef550a89a5efe1f6da2be3` | same |
| One-update `sim.log` | `76be3c008cceae6acdefb519b7bfdc5c9d9db3aa3aac2f6609fb00b7532bb3c2` | `8331c2b2ecdc357d056ee6ab730c5341daad577460215ce1392c46c4d42b0ca3` |
| One-update `sim_stats.json` | `7ae1b60d85937fc7f1f8fdf5876bb4bcc8d5570091db5baed85783257e672e5f` | `51666e345f9ad66a38c5c7a846f335cf5bea1747d16779ab57774649f0e1a550` |
| Full `simconfig.json` | `ac8861b1a0ab97042fb33484d83a4d3ef124877e9bef550a89a5efe1f6da2be3` | same |
| Full `sim.log` | `daf1a63a24676c1053ee7c827e4baa776a26ba7a238025f15876b25ac12c8b07` | `3c13759af9265fb36a12b2c0ed807e2d9fec7881da0a0cdf1dea07598299c181` |
| Full `sim_stats.json` | `d048107863d56fac72bb813660d45513c997c7f47aea4a7b57887ed17691b58c` | `7270d1de5698f8bef0465a762bb7c77fee01e0926b94cbce4e6d757d5bcfde40` |

The scientific result records and explicitly timestamped regions are
identical. Raw logs differ only in invocation IDs, host wall time, and idle
shutdown bookkeeping. Full runs report the same 16,515,605 wavelets,
45,684,334 instruction dispatches, and 199,035,919 pipelined instructions.
One-update runs likewise agree at 1,232,331 wavelets, 3,137,030 dispatches,
and 13,237,870 pipelined instructions.

## Claim boundary

This result establishes a distributed, two-RHS, Jacobi-PCG QEq solve for one
exact LAMMPS-exported 105-atom operator rounded to f32 across 105
WSE-3-targeted PEs in the Fabric Simulator. It validates independent masks,
shared sparse traversals, packed
rectangle reductions, reliable residual refresh, charge reconstruction, and
strict host-side chemistry/numerical gates.

It is not a WSE-3 hardware result and does not report wall-clock latency,
throughput, power, or energy. The baseline replicates two full 105-element
vectors through allreduce; it is intentionally communication-heavy and not yet
the topology-aware sparse exchange proposed as the systems contribution. It
also covers one frame, one trajectory, one seed, and one tolerance. The next
scientific gate is resident replay of frames 0 through 15, followed by an
allreduce-versus-sparse-exchange ablation and chemically distinct trajectories.
