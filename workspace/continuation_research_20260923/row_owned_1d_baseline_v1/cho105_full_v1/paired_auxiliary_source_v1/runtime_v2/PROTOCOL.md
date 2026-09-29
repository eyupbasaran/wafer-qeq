# ABI8 runtime v2: exact compiler metadata correction

The preserved v1 preparation failed locally before controls or SSH. The source
candidate declares pcols/prows; authenticated compiler out.json declares exactly
nrows=105, ncols=105, pcols=7, prows=5, max_row_group_nnz=196 as strings and an
empty colors map. Version 2 requires that entire exact object. It does not ignore
unknown keys or weaken build/receipt authentication.

All SDK calls, numerical gates, 32-read/full-CSR contract and original chi/B
fixture are unchanged. Version 2 gets a fresh runtime namespace/control folder
and final-audit folder. The original source, failure capture and fixture remain.

Before operational preparation, a bounded local integration test replays the
actual driver preflight and complete actual compile/ACK/component/ELF/CSR/package
preparation in a fresh same-depth staging folder. It imports generated controls
with process creation disabled and tests their package/prior admissions. This is
local source/package validation, never an SDK run or operational launch. During
this test only its not-yet-written test-result qualification is omitted; actual
preparation requires the completed test capture. The staging folder is marked
DO_NOT_LAUNCH and must never be used operationally.
