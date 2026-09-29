# One source-association falsification control

The accepted NumPy-reduction residual-update case is preserved. This single new
frame997/seed0 control changes only the FP32 SUM provider. Each PE first evaluates
(row0+row1)+row2. The40-wide row reduction starts with x39's own word and adds
x0 through x38. The25-high column reduction starts with y24's own row result and
adds y0 through y23. Broadcasting performs no arithmetic. A pinned standard-library
integer binary32 oracle checks this vectorized NumPy replay before execution.

Every SUM includes both local and global association, including projections,
norms, constrained preconditioning, rho and charge gates. The two co-packable
rho/rr lanes are independent and use the same association. The prospective phase
ledger is unchanged; it excludes protocol/guard lanes and is not the call count of
the current native pilot, which packs(value,census,error) for each logical scalar.

All other arithmetic, naive Hp/Neumaier Hq, cold start, checkpoint period16,
cap200, online5e-7, independent residual/charge1e-6 and neutrality2^-24 remain
unchanged. Inputs/intermediates in the modeled reduction must be normal or zero;
subnormal/nonfinite values fail closed. IEEE signed zero and per-add rounding
are tested. This still does not emulate CSL division, square root or execution.

One case, at most110s under120s watchdog, no retry. Preserve every outcome.
Prepare/test only until parent review; no SDK, native operation or performance
claim. The method remains the established Gould-Hribar-Nocedal residual-update
baseline. The control asks whether its accepted host outcome survives the actual
source-defined SUM association, not whether a new numerical method was invented.
