# Trace bulk-copy hypothesis, before compilation

Baseline: measured ordinary-only kernel b048ee0a...f1b7, receipt994093e6...b2dd6.
Only the bodies of pilot_capture_u/f change; all20calls/offsets/lengths/order,
105words per epoch, two epochs and every later check/arithmetic operation stay
byte-identical. The selected grid contains996stubs and must never execute.

Each helper loads fresh memory-only mem1d descriptors into existing dest2 and
src1=3 DSRs, then performs synchronous mov32. No async flag, microthread, fabric
operand, queue, new DSR or new named data array. f32 capture uses a32-bit move,
not a numeric conversion. Sources and destination are separate named buffers.
Every destination span lies inside its105-word epoch block in the210-word array.

Legal entry is DONE callback after native H completion and common allreduce
completion; active becomes false before pilot_h_done. Native transfer-drain
checks are unchanged. Memory descriptors explicitly reload previous DSR state.
The copies finish before poison checks, pilot_v arithmetic and the next reduction;
subsequent arithmetic reloads its own DSRs. This is intended legal-path reasoning,
not arbitrary malformed-callback recovery proof. External custody stays bounded.

SDK documentation consulted: Cerebras SDK1.3 mem1d runtime properties and1.1
DSR semantics, consistent with local2.10 native runtime descriptors and mov32
src1 operands. Official public main SDK URLs were unavailable. Installed2.10
compiler remains the authority for this candidate's acceptance. No claim that
source-line attribution worked: preserved DWARF decoding still rejects target
relocations. Do not claim loops are proven unrolled or predict reclaimed bytes.

This is a low-cost measured hypothesis, with uncertain benefit. At most one
240-second selected compiler. Advance only after linked48128B gate passes on
all4owners. If no fit and less than1024 additional raw bytes saved on any owner,
retire this copying intervention; no repeated variants this window. Even larger
raw savings do not prove fit or speedup. Record descriptor/static-state changes.
Timing values may change because instrumentation cost changes; record meanings
and arithmetic ordering remain the same. All runtime/numerical proof is deferred
until a genuine full-grid linked qualification succeeds.
