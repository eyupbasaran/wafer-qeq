# Independent retrieved-source review

Reviewed 2026-09-09, read-only; no SSH or simulation executed by this reviewer. Scope: both retrieved logs/stdout/stderr, run/protocol metadata, raw export header, initial state-dump records, force-field/source warning, binary inventory and dump hashes. The independent sparse validator was still pending at review time.

## Status and claim boundary

Both serial `run 0` processes returned zero and produced the expected timestep-0 state. The stock and exporter state dumps share SHA-256 `d3570013428e6725d803214b06f6297df3009caa3a82c2107857f47014da10fd`. This is strong evidence of export nonperturbation for this one initial configuration; parsed full-content comparison and algebra remain the sparse validator's responsibility.

After those gates pass, the accurate description is **first exact-source qualification of the water3000 starting frame in this project**. Earlier CHO sources were already qualified. This operation extends the trusted workload evidence; it demonstrates neither an optimization improvement nor generality across molecular systems.

## Required caveats and counting conventions

- There are 3,000 atoms in a periodic 31.0430456-Angstrom cube. The official input's `replicate 1 1 1` changes no system size. Only O/H atom types are mapped; the force field cites Achtyl et al., Nature Communications 6, 6539 (2015).
- Both logs contain the same warning: `Changed valency_val to valency_boc for X`. The pinned reader applies a compatibility rule to the force-field X entry. X is unused by this O/H type mapping; it is not an exporter-specific warning. It should be documented, not silently removed. No QEq convergence-cap warning or other warning/error was found in these logs; both stderr files are empty.
- The export reports **628,433 half-matrix entries**. Confirming unique non-self pairs would imply 1,259,866 CSR nonzeros including 3,000 diagonal entries. Defer the final nnz/degree claim to sparse validation. The log's 971,932 neighbors and 323.97733 neighbors/atom describe the LAMMPS neighbor list with 10.5-Angstrom master cutoff and ghost bookkeeping; they are not QEq matrix nnz/degree. The QEq cutoff is 10 Angstrom.
- Native `matvecs_s=39` and `matvecs_t=31` include one initial residual product each: **38 and 30 solution updates**. Both counts are below cap 400. Source tolerance is 1e-6 in its Jacobi-weighted norm, not ordinary relative residual. This setup frame has cold starts and cannot assess predictor history or schedule reuse.
- `run 0` performs setup without MD integration. Loop-time sections contain effectively zero work; their tiny times and CPU percentages have no useful performance interpretation. The approximately 539.2-MB reported source-process allocation is not accelerator memory demand.
- Temperature 300 K was assigned by initialization. Instantaneous pressure 780.34 atm and density 1 g/cm3 at step 0 do not establish equilibrated liquid-water sampling or physical trajectory accuracy. No equilibration or integration stability was tested.

## Smallest defensible next step

Finish and freeze the sparse single-frame source/algebra/nonperturbation gates, including exact comparison against the earlier reconstructed matrix. Then use the qualified raw operator for bounded baseline checks; do not silently relabel earlier reconstructed-operator iteration results as source runs. A separately scoped matched stock/exporter short trajectory is the next source-data extension if temporal hypotheses remain worth testing. It must validate native history, per-frame convergence and export nonperturbation. A short trajectory supplies related snapshots from one water family, not independent samples or proof of equilibration. Multi-family applicability and simulator time-to-solution remain later, separate tests.
