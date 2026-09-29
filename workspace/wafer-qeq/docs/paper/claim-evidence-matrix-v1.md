# WaferQEq claim/evidence matrix v1

Machine-readable source of truth:
`claim-evidence-matrix-v1.json`.

Evidence cutoff: 2026-07-25.

| Claim ID | Status | Paper-safe result |
|---|---|---|
| `E-CHEM-001` | Supported | Source-exact LAMMPS/ReaxFF-derived CHO105 frame zero. |
| `E-PROV-001` | Supported | Six geometries qualified; 54 retained invocations and campaign provenance gates passed. |
| `E-BATCH-001` | Supported | Batched exact transfer beat split exact transfer over all six preregistered nondegenerate CHO105 rectangles; `D_worst=-335` cycles per implemented gather. |
| `E-BATCH-002` | Supported | Batched-versus-split improvements ranged from 3.20–37.23% for summed gathers and 0.95–16.37% for the complete solve. |
| `E-TRAFFIC-001` | Supported negative result | Exact arms used 71.82–74.81% fewer modeled payload word-hops than control, but batched remained slower than control on every geometry. |
| `E-ORIENT-001` | Descriptive only | All three tall orientations showed a larger batching benefit than their reciprocal wide layouts. |
| `E-CORR-001` | Supported; disclose | A validator-only post-run correction changed no measurement, scientific result, hypothesis, endpoint, or support rule. |
| `F-SPARSE-001` | Unproven | Planned graph-selective sparse-exchange speedup claim. |
| `F-MODEL-001` | Unproven | Planned held-out analytical crossover-model claim. |
| `H-WSE3-001` | Unproven | No physical WSE-3 evidence exists yet. |

The completed Gate E claims are finite CHO105 frame-zero Fabric Simulator
claims. They do not establish system-size, trajectory, chemistry-family,
full-wafer, or physical-hardware generalization.
