# WAFERQEQ_QEQ_SYSTEM v1

`fix qeq/reaxff/export` writes one UTF-8 text file per QEq invocation. The
filename is `waferqeq_<fix-id>_<timestep>.wqeq`, inside the directory named by
`WAFERQEQ_EXPORT_DIR` or the current directory when that variable is unset.
The directory must already exist.

The header metadata fixes the source commit, timestep, canonical QEq units,
restricted-triclinic cell vectors/origin, PBC flags, cutoffs, solver tolerance,
iteration cap, history depth, per-RHS matrix-vector counts, and record counts.
`matvecs_s` and `matvecs_t` are the exact values returned by upstream `CG()`:
each includes its initial residual matvec, so the number of solution-vector
updates is `matvecs - 1`. The `atoms` section is sorted by global atom tag and
contains:

1. global tag;
2. LAMMPS atom type;
3. raw per-type `chi`;
4. the effective diagonal `eta` used by LAMMPS;
5. raw per-type `gamma`;
6. wrapped local-atom coordinates `x`, `y`, `z` in the exported restricted
   Cartesian frame;
7. the exact first and second right-hand sides, `b_s` and `b_t`;
8. upstream predictor starts `s0` and `t0`, captured after `init_matvec()`;
9. final raw LAMMPS fictitious-charge vectors `s` and `t`, with their upstream
   signs unchanged;
10. the final charge after upstream `calculate_Q()`.

The exporter records solver state; file creation alone does not prove that CG
converged. For this pinned implementation, `matvecs_s < max_iterations` and
`matvecs_t < max_iterations` prove that both upstream loops exited through the
residual-tolerance condition rather than the iteration cap. A validator should
also recompute `H*s-b_s` and `H*t-b_t` from the exported values.

The `offdiag` section contains the exact entries assembled by upstream
`compute_H()`, identified by endpoint tags, plus the exact `x[j]-x[i]`
displacement used by that entry. When tag order is swapped to canonicalize an
edge, the displacement sign is also reversed. Records are sorted by tags,
displacement, then value. A consumer constructs `H` by placing `eta` on the
diagonal and accumulating every edge symmetrically. Do not deduplicate equal
tag pairs: multiple periodic images are separate contributions. If
`tag_i == tag_j`, the self-image edge contributes `2*value` to the dense
diagonal, matching the two endpoint updates in upstream `sparse_matvec()`.

Each file is a self-contained algebraic and geometric QEq frame, not a bonded
molecular topology. Values are printed under the classic C locale with C++
`max_digits10`, sufficient to round-trip a binary `double`. Existing output
files are never intentionally truncated: a name collision aborts the run.

Version 1 rejects electric fields, dual CG, matrix-free execution, subset
groups, and MPI sizes above one. Accordingly, `b_s == -chi` and `b_t == -1`
for every exported atom. Those restrictions are part of the format contract,
not merely current implementation details.

## Native predictor trajectory recurrence

For a newly constructed fix, all four history slots start at zero. With
newest-first final histories `h[0]..h[3]`, the pinned source computes
the next raw starts in this exact evaluation order:

```text
t0 = h_t[2] + 3 * (h_t[0] - h_t[1])
s0 = 4 * (h_s[0] + h_s[2]) - (6 * h_s[1] + h_s[3])
```

After forming the charge, upstream shifts each history right and inserts that
frame's final `s` or `t` at slot zero. Thus the first exported frame must have
exactly zero raw `s0` and `t0` when the exporter fix is installed immediately
before the sequence, as in `experiments/001_cho105_export/in.trajectory`.
