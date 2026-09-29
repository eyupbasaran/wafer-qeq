# Prospective resident-solve comparison

Fixed development problem: original CHO105 frame zero, identical represented H32,
electronegativity and diagonal-preconditioner words, 7-by-5 PE grid, three rows per
PE, unchanged matrix/row ordering. SDK Fabric Simulator only.

Compare three independently accepted cold solves: uncentered paired auxiliary
ABI8, centered paired auxiliary ABI8, and projected residual-update ABI6 with only
the QFP print helper/calls removed. Do not use the earlier instrumented ABI6 cycles
as the matched comparator. Keep all failures/nonacceptances visible; no ratio of
accepted solves can be formed when either endpoint fails.

The primary interval is the common root PE's 48-bit resident TSC difference.
Inspect the authenticated source boundaries for each arm: after local cold state
initialization/input checks and before the paid startup collective, through the
final consensus callback and before command-stream unblock. This includes solver
work, checks/refinements, communication, numerical operations and guards. It
excludes preceding local initialization, SDK load, host transfer, and the final
unblock tail. Call it the startup-collective-inclusive resident interval, not an
end-to-end application time. Decode actual raw MEMCPY16 records and merged capture,
require only the root to have nonzero clocks and require positive nonwrapped time.

Both paired variants must use identical compiled geometry, operator implementation,
input words, clocks and numerical gates. The centered cached-RHS construction is
paid within the resident interval. Centering is a conventional baseline improvement,
not a novelty claim. The projected and paired operators have different lane widths;
report actual useful H products and physical H traversals separately. SUM values,
mathematical phases, guard collectives and terminal consensus are distinct counts.

Every result must bind source/candidate, compile receipt, complete matrix
initialization, actual runtime receipt/capture, full runtime CSR persistence,
termination and ACK/cancel evidence, canonical terminal ledger and independent
original-problem endpoint acceptance. Report the actual online metric separately
from independent FP64 evaluation. Conditional terminal arithmetic replay does not
prove the whole native Krylov trajectory. No expected iteration count is required.

Each arm is one bounded run. Present raw cycles and descriptive ratios without a
variance estimate, hardware speedup, scaling claim or universal algorithm ranking.
The last-H timestamp is a differently scoped interval and uses differing terminal
q vectors; it is not an isolated matched-vector operator benchmark. No QFP-based
decomposition or subtraction of instrumentation overhead is available here.

Decision: adopt the fastest independently accepted conventional baseline for this
case. Do not preserve a preferred formulation narrative if it loses. A small-case
ranking is useful evidence for subsequent memory/concurrency work, and does not
by itself establish a publishable contribution.
