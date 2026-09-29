# Local compensated ordinary-SpMV candidate

This source candidate is restricted to one epoch-1, mode-0 product in a fresh
40-by-25 runtime. It has not been compiled or executed. It does not establish
repeated-call behavior, a full solver, 50-by-30 qualification or performance.

The original matrix initializers, layout, ownership mapping, protocol module,
third-party collectives, train routes and packet formats are preserved. Only
`hypersparse_spmv/pe.csl` and the wrapper's admission guard in `kernel.csl`
change. `candidate-v1/changes.diff` records the complete source change.

The candidate uses scalar Neumaier updates in three places:

1. Separate north and south local sums retain separate correction arrays.
2. Once both compute trains finish, each row merges sN, cN, sS and cS in that
   order, then rounds sum+correction to one FP32 transmitted/local partial.
3. Local, west-arriving and east-arriving partials enter an owner accumulator
   with its own correction. Final sum+correction is applied once, before the
   existing end timestamp and output export.

The ordinary reset clears all three correction arrays before any train starts.
The two 120-element directional arrays and three owner corrections add exactly
972 declared data bytes per PE. Additional compiled code, stack/register use
and linked memory fit remain unknown. Inherited unreachable serial-Hq storage
is retained in source for a small, auditable diff; actual linker elimination
must be inspected rather than assumed.

The runtime mode is specialized to compile-time zero. Both wrapper and native
entry reject other modes/epochs; the public serial-carry entry is an error-only
stub. The communication protocol itself is unchanged for the admitted call.
No new manual arithmetic DSR use is introduced.

The scalar microprobe passed exact arithmetic observations, and the local
directional model passed its fixed input/association screen. Those results do
not certify this operator. Its compiler context, north/south task selection and
owner arrival order differ from the microprobe and finite host associations.
Explicit product and arithmetic temporaries are retained, but the eventual
operator ELF still needs a frozen native numerical screen against the unchanged
residual and charge thresholds. No threshold is relaxed by this candidate.

## Completed checks

Fifteen source-preservation tests passed. Independent review rehashed all 1,009
source files: only the two files listed above changed, and all 1,000 matrix
initializer files are identical to the preserved original. The review checked
reset ordering, all three owner-accumulation sites, the four-term directional
merge, and final correction before the end timestamp.

The directional host model passed all 12 fixed cases (three saved charges,
two own-chunk assignments and two owner orders). Its maximum projected product
error was 2.658077221434439e-7 against the unchanged 5e-7 screen budget. For
q55, the host residual proxy was 4.107433420277492e-7. These are host-model
results, not measurements of the distributed candidate. Ten model tests passed.

The candidate manifest SHA-256 is
`e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7`.
The complete source diff SHA-256 is
`c1f978c679a34c149d1c979fcbe1e2455d96d8ca04e2a3afd3b169d77640706f`.

The next validation step is a bounded compile and linked-memory review,
followed, if those pass, by the same native q55 arbitrary-input numerical
screen. Neither step has been launched for this candidate. Full-solver
integration and performance evaluation remain subsequent work.
