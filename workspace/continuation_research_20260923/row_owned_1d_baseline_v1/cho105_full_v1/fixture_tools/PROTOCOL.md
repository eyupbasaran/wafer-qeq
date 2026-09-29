# Complete CHO105 frame0 fixture and references

This is the complete neutral105-atom CHO system from the frozen LAMMPS ReaxFF
export, not a submatrix of water3000 or a principal system. Original atom array
order is retained. The105 rows map to35 owners on7x5 with three complete rows
per owner. Frame0 has4239 stored coefficients, maximum66 per row and maximum196
per three-row owner. The dense source reconstruction preserves every periodic
edge record, including both symmetric contributions and twice a self edge.

The source objective is chi^T q +0.5 q^T H q with sum(q)=0. Units and the exact
LAMMPS/force-field/exporter provenance are retained. The generated dataset is
local-only pending redistribution review. We do not infer a molecular bond
graph or claim that105 atoms form one molecule. No force/energy-error tolerance
has been established by the fixed1e-6 charge validation allowance.

The stored operator is an exact entrywise FP32 cast of original H64; chi is
similarly cast. Casting must preserve all nonzero coordinates and symmetry.
Jacobi B=w is the FP64 reciprocal of the represented diagonal, rounded once to
FP32, matching the existing preparation convention. Solver archives contain
only H32, chi/B/w and the identity permutation. Source charges, auxiliary
solutions and reference charges are never read by the loader or supplied to a
solver.

After source/test review, freeze the preparation plan. A separate bounded
invocation with that explicit plan SHA may prepare the fixture and compute
two independent reference formulations for each of original H64/chi64 and
represented H32/chi32 promoted to FP64. Each uses an auxiliary two-RHS solve
and a full106x106 KKT solve with the qualified pinned reference helper.
Four solve factorizations/four calls/six RHS are allowed in total, plus two
FP64 Cholesky SPD checks. All equation, neutrality and cross-solution gates
must pass; the KKT multiplier sign is also checked. Reference preparation is
bounded110s cooperative inside120s external watchdog, no retry. Failures and
partially produced reference arrays are retained in the fresh fixture-v1.

Downstream controls are cold0 strict P2 and the known constrained-residual-update
method, both using forward naive FP32 Hp and full-row Neumaier Hq, separately
rounded products, and the7x5 SDK SUM association. Both retain online5e-7,
offline projected residual1e-6, maximum charge error1e-6, neutrality2^-24,
period16 and200 updates. The original-H64 endpoint is reported separately;
the represented reference defines the unchanged solver acceptance contract.
No solver run is part of fixture preparation. Neither compilation nor native
fit, completion, timing or broad chemical generality is established here.
