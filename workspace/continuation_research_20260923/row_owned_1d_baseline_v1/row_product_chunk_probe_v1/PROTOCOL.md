# One-PE product materialization falsifier: source only

Fixed16 entries: lengths1,63,64,65,66,429,430,431, each naive then Neumaier.
Each entry executes scalar then chunk64 on unchanged synthetic inputs.
Noncontiguous addresses, nonexact products, signed zeros and cancellation
crossing64 are included. Long rows repeat indices: this is a primitive test,
not canonical scientific CSR or a full H operation. No selection from results.

The generator copies correctedCHO arithmetic state and error/regular/checked/
fp_add/fp_sub/fp_mul/abs byte-for-byte. Both reductions preserve forward order,
separate products, four checked Neumaier additions and one final correction.
Chunk sum/correction persist across all boundaries. No FMAC/tree reduction.
All3DSR2 views reload every chunk; there is no NoC or asynchronous operation.
Reversed multiply operands preserve admitted finite-normal/zero products;
actual lowering/rounding remain native qualification obligations.

Added prospective operator scratch256B plus2DSDs and unknown code/alignment.
Probe-only two448-word product logs cost3584B. Both timed paths write one
product record and increment one term counter. Timing includes matched product
recording and checks, and vector timing includes packing/setup/tails. Validation
and poison/reset are outside both intervals equally. Fixed scalar-first ordering
is a single-run limitation; these are not uninstrumented production row costs.

Portable: driver.py,fixture.py,contract.py; model.py/audit_saved.py stay local.
OneSDK session,16starts,64H2D,208D2H,32exclusive raw captures. Read every input
before launch and after both paths; audit all products/tails/output/status/clocks.
No anticipated output is sent. Exact params max_terms448/qsize257. Actual new
compile/source/ELF fit and runtime receipt/ACK gates are not supplied here.

First source/tiny/mock review; root owns any subsequent native admission.
600sSDK/780supervisor/840outer plus180publication is only a prospective reuse
option, not an extended window. If complete review/admission cannot fit the
19UTC deadline, retain this as uncompiled/unrun source. Stop on bit mismatch,
fatal, custody failure or complete row-cost non-win; no FMUL-only speed claim.
