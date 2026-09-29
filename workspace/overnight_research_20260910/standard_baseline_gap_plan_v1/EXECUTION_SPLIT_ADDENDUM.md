# Separate native partition generation from local numerical screening

This addendum refines execution placement only. It preserves PLAN.md's six
partition calls, seeds, objectives, options, exact-three cardinality gate,
existing three control memberships, common placement, ten-solve upper bound,
numerical recurrence, two joint accuracy milestones and adverse-result rules.
The earlier final sentence "no VM is needed" is superseded by this dependency
route. No partition, package installation or solve is authorized or executed by
this document.

## Why split the work

The parent reports that the selected official PyMETIS release 2025.2.2 has no
compatible Windows binary wheel and WSL is absent. Building its native extension
on Windows would expand dependency scope. The parent has identified an official
Linux CPython 3.10 wheel, reported SHA-256
`8195db2a4d217a8a20e6126dd765d636e68164b8cdea66e1f14a798a89403c39`.
Its compatibility still requires the actual SDK Python version, architecture,
libc, wheel tag, and required-library qualification. A wheel filename or hash
alone does not establish that it can import in that environment.

Use the VM for **CPU METIS partition calls only** if that dependency gate passes.
Keep the authenticated matrix, QEq reference, local solver implementation and
all numerical screening on the existing Windows Python311 environment. No
Cerebras compiler, device runtime, simulator, scientific MD engine or solver is
needed by the partition operation.

## Input boundary

Locally authenticate the exact source H64 before creating a fresh graph bundle.
Compute the undirected normalized strengths and mirrored integer edge weights
once using the already frozen formula. Do not recompute floating weights on the
VM. Package only:

- CSR `xadj` and `adjncy` for the full off-diagonal graph, including both
  directions in sorted canonical original-row order;
- the directed integer-weight array aligned exactly with `adjncy`;
- unit vertex weights and sizes, equal target fractions, the six-entry case
  ledger, and the complete requested option specification;
- a manifest binding canonical matrix SHA, graph-array shapes/dtypes/bytes and
  SHA values, integer overflow limits, symmetry, and unit-size volume semantics.

Do not include chi, auxiliary RHS, q-reference or candidate solver outcomes in
the remote input. METIS requires no access to those. Save any necessary wrapper
conversion dtype and its compiled index-width report; use no implicit narrowing.
At most 1,256,866 directed off-diagonal edges are expected from the current
source dimensions; the exact inventory must be derived and authenticated before
packaging, not accepted on this estimate. NumPy arrays avoid Python edge objects
and a large NetworkX representation.

## Remote CPU qualification and fixed execution

The parent should choose an explicit isolated namespace and operation budget.
Authenticate the wheel and its installed/extracted inventory without changing
the existing SDK environment or system packages. Prefer a namespace-local
import target to an environment-wide installation. Reject incompatible ABI,
missing libraries or unsupported options; do not build from source or fetch
unplanned dependencies as a fallback.

Before full-data cases, run only the planned tiny graph checks: both objective
definitions, mirrored adjacency, weighted-cut accounting, unit-size volume
conservation, deterministic option/seed pass-through, range and cardinality
failure behavior. Preserve software identity and resolved option arrays.

For each of the six frozen source cases, call METIS once. Preserve its original
labels, objective integer, elapsed CPU-operation time, return/exception state,
partition cardinalities and peak sampled memory. An ineligible cardinality result
does not get repaired, reseeded, relabeled into triples or solved. Normal case
failure is retained under the existing plan; dependency, global resource or
global time failure stops the batch. No within-case retry is allowed.

Return the original 3,000-label vector for every returned case, hashes and
metadata. Labels may be compressed in an NPZ, but preserve exact integer type and
values. Inputs and outputs remain in their fresh namespace. This preparation
must not overwrite native baseline, profile, source-qualified or presentation
artifacts.

## Local acceptance and solves

After retrieval, authenticate the output and graph input identities. Independently
recompute cut or volume from graph arrays and labels, validate complete cover,
label ranges and exact part sizes, and verify the returned six-case ledger.
Retain objective values even for cardinality-ineligible cases. Weighted CUT is
checked against the fixed integer array; continuous-strength cut is only an
additional reported metric, never a substitution for the METIS objective.

Only eligible membership vectors cross into the solver stage. Canonicalize their
groups internally and apply the same prospective periodic-centroid Morton owner
placement to all nine map families. Fresh memory/communication counts must use
that placement. Parent review can gate the local solver batch after the remote
membership evidence has passed, without changing the memberships or policies.

Run at most the originally specified ten local FP64 trajectories. Every q iterate
uses canonical source-row H64 arithmetic order; membership changes the block
preconditioner, not the sparse matvec summation order. Preserve full trace and
true-certificate accounting and use the same two joint milestones. Partition
CPU time, download/preparation, block setup, solver CPU time and hypothetical
amortization are separate columns. None is a simulator-cycle estimate.

## Bounds and decision meaning

Retain the 120-second limit per partition or solve and the original combined
900-second source-case budget. Since execution is split, maintain a common
declared ledger of the two stages' bounded execution durations; do not silently
grant each stage another 900 seconds. Namespace setup and tiny qualification
checks are separately bounded preconditions, with their costs reported. Retain
the original 2 GiB sampled process-memory and fresh-output bounds. The parent
sets explicit transport and watchdog bounds for any remote operation.

This route qualifies a missing standard partition baseline. Its outcomes can
weaken the selective-overlap motivation or justify further cost calibration.
They cannot establish novelty, a physical-chip result, chemical acceptance,
full-solver speedup, or the cost of a deployed partition-selection policy.
