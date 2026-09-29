# Single-frame sparse validation protocol

The validator is a new source-qualification path. It does not invoke LAMMPS, a simulator, the old multi-frame converter, dense conversion, or a new scientific solve. It reads explicit source files and writes only one new exclusive output directory. A failed validation is retained.

## Frozen validation implementation

- `sparse_validation.py` SHA-256: `ebc32972794a51f8c9c729adb05c4cb6a48ad7615f2e9013eb6c25aa6b9c86e3`.
- `test_sparse_validation.py` SHA-256: `7f97050442aa2ab58c3c9e787af19ccec2dfe4df2aca91c50f20e7b185599da4`.
- 34 focused CPU tests passed on the existing Python 3.11 interpreter at `C:/Users/eyupa/AppData/Local/Programs/Python/Python311/python.exe`; unittest reported 0.036 seconds for the test body.
- The first test invocation using the bundled primary runtime stopped at import because SciPy was unavailable. No fixtures or scientific computation ran in that invocation. No package installation was performed.
- Successful test fixtures and the intentional failure-capture test remain in `sparse-validator-tests-tzx1n68_`.

## Checks and thresholds

| Check | Acceptance rule |
|---|---|
| Format and completeness | Exact headers, metadata contract, declared counts, positive unique sorted atom IDs, known canonical edge IDs, finite values, sorted edge records, exact end marker, no extra frame/content |
| Source settings | Pinned commit metadata; serial assembled non-dual/no-field format; fix ID `1`; timestep zero; cutoff 0–10 angstrom; history depth four; default expected tolerance `1e-6` and maxiter 400 |
| Source starts and signs | Exact zero `s0/t0`; `b_s=-chi`; raw `b_t=-1`; normalized `t_wafer=-t_raw` |
| Sparse assembly | Add each half-edge to both endpoints. A self-image contributes twice its value to the diagonal. Sum repeated contributions; never delete duplicate image records. Remove exact numerical zeros only after summation, retaining all raw records separately |
| Source versus saved candidate | Frozen candidate hashes; identical IDs/types and numeric sparse pattern; maximum entry error at most `2e-12`; exact expected chi/eta/RHS and gamma values |
| Geometry | Periodic position and cell/origin agreement within `2e-12`; raw displacement points from canonical low tag to high tag modulo the cell; positive raw distance at most cutoff plus `2e-12` |
| Water inventory | 3,000 atoms, 1,000 O/type 1 and 2,000 H/type 2; 628,433 half-edge records; 1,259,866 nonzeros; no repeated tag-pair or self-image entries in this box, whose side exceeds twice the cutoff |
| Non-perturbation | Stock and exporter dumps byte-identical and parsed-identical, including positions, types, charges and box; source-export charges exactly equal parsed dump charges |
| Convergence count | Each upstream returned matvec count is positive and below maxiter; updates are reported as matvecs minus one |
| Recomputed source residual | `sqrt(sum(r_i*r_i/eta_i))/norm(b,2) <= max(1.05*source_tolerance,5e-14)` for both auxiliary systems |
| Charge algebra | Recompute `u=fsum(s)/fsum(t_raw)` and `q=s-u*t_raw`; maximum charge discrepancy at most `5e-12*max(1,max(abs(q)))` |
| Charge conservation | Absolute `fsum(q)` at most `1e-10` elementary charge |

The edge inventory and exact candidate identity are inherited from the preserved reconstruction and acquisition metadata, not inferred from the newly retrieved source result. Numeric thresholds were fixed before inspecting real water validation results. A separately authorized tighter source pair can supply explicit expected-tolerance/maxiter CLI flags; that does not change the residual rule.

## Important distinctions

LAMMPS uses the recursive preconditioned quantity `sqrt(r^T diag(eta)^-1 r)/norm(b,2)` to stop. The validator recomputes a fresh residual with the exported matrix. The source eta remains the preconditioner even if periodic self-images add to the assembled diagonal. Both the source-weighted residual and ordinary Euclidean relative residual are reported; they are not the same tolerance definition.

The source's second system has a negative right-hand side. With `u=sum(s)/sum(t_raw)`, the charge is `s-u*t_raw`, normalized positive-RHS `t=-t_raw`, and the stationarity multiplier for `Hq+chi+lambda*1=0` is `lambda=-u`. Sorted host summation need not reproduce the upstream accumulation order exactly, so the charge-algebra check has an explicit small floating-point allowance. Non-perturbation of the two source charge dumps itself is required to be exact.

The validator reports stationarity infinity norm, a scaled stationarity backward error, and a bound derived from the two fresh auxiliary residuals plus charge-reconstruction error. It does not impose the old validator's unrelated fixed `1e-8` absolute KKT threshold on a source run stopped at `1e-6` in a different norm.

Source counts include an initial residual matvec even for zero starts. Sparse products used by the validator are independent host checks and are never added to source solver counts or described as source execution performance.

## Output and claim boundary

The exclusive output contains `source_hessian_csr.npz`, `source_vectors.npz` and `validation.json` when parsing reaches sparse assembly. Raw atom fields and edge records remain in the vector/evidence archive; the raw text file is bound by hash. The JSON records all gates, measured residual norms, discrepancies, source metadata, input/output hashes, and failure details. Inputs are hashed again before accepting a completed evaluation.

`PASS_SOURCE_FRAME` establishes the captured timestep-zero source frame and reconstruction comparison under these checks. It does not establish an equilibrated trajectory, a positive-definiteness certificate, an independent high-accuracy solution, force/energy accuracy, or device performance. Those remain separate qualification steps.
