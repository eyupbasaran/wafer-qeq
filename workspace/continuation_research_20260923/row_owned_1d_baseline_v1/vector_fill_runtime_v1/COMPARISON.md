# Matched vector-fill comparison

`compare_saved.py` is a saved-evidence-only follow-up. It requires the explicit
successful candidate final-audit hash; baseline audit and source identities are
fixed. Each side's receipt, ACK, complete raw readback files, protocol and clock
words are joined before comparison. All 3000 input and output words must match.

Report both clocks separately: the full same-PE profile[0]→profile[7] interval,
and root READY-broadcast→DONE-broadcast interval. The latter excludes initial
matrix/input validation and PRECHECK. Report root and the baseline's slowest
local PE, all 1000 paired local fractions, and maximum local durations. Different
PE absolute clocks are not aligned; maximum local duration is not global makespan.

The 20% decision threshold is unchanged. A phase-only improvement cannot satisfy
the full-interval criterion. All phase summaries and losses are retained. There
is one instrumented simulator pair, no variance estimate, full-solver timing, or
hardware claim. The original ordinary q55 checkpoint-screen rejection and
`accepted_solver_endpoint=false` remain visible.

After independent candidate finalization only:

`python -B compare_saved.py --candidate-audit-sha256 ACTUAL --output FRESH_RESULT.json`
