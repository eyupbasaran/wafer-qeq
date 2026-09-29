# Memory ledger v2: explicit qualification buffers

The first generator output is retained unchanged. Its `input_output_witness_bytes`
entry allocated only 24 B, insufficient for retaining input, middle and output
for **both** setup and one application. The qualification interface also needs
an explicit output vector and a private reduction payload rather than assuming
unproved aliases with the old controller. This is a design-accounting correction,
not a change to any measured numerical or timing result.

Per PE, v2 replaces the 24 B witness entry with 72 B (2 actions x 3 vectors x
3 words x 4 B), adds 12 B for output y and 16 B for a four-f32 SUM payload.
The total increase is **76 B per PE**. `memory_ledger_v2.py` mechanically derives
all 35 rows per variant from the unchanged v1 output and checks the sums.

| Proposed packed data maximum | v1 (superseded) | v2 |
|---|---:|---:|
| Endpoint-disjoint, 21 phases/product | 1,838 B | **1,914 B** |
| Rectangle-disjoint, 95 phases/product | 3,910 B | **3,986 B** |
| Serial, 220 phases/product | 7,410 B | **7,486 B** |

These are neither linked sizes nor fit proofs. Code, compiler temporaries,
alignment, stack, SDK-internal state/DSDs, route configuration, and duplicated
parameter materialization are excluded and unresolved. The old 4,864 B minimum
headroom cannot be subtracted from these numbers to declare success. All 35
newly linked images must pass a fresh complete memory audit.

## Buffer lifetime and ownership

- G/GT CSR arrays are immutable, separately stored, and never transposed in place.
- 105-word gather cache is private to the factor engine. Reset/poison before
  every product; only local owner block and validated remote blocks are readable.
  Read CSR columns only after exact expected-owner coverage and common joins.
- Three-word input snapshot is immutable until every send callback and final
  phase join complete. G consumes r (or ones); GT consumes the saved G middle.
- Three-word middle, three-word setup w and three-word application y are distinct.
  Do not alias any H, old pilot, or transpose proof buffer in the first build.
- Five-word TX and RX buffers are distinct. Neither may be reused while its
  operation is armed; even an invalid application packet must complete before
  the prescribed remaining phases drain.
- Private four-f32 reduction payload is `[send_done, recv_done, sticky_error,
  invalid_phase_state]`, each contributed as 0 or 1 per PE. Integer sums <=35
  are exactly representable. Use only the frozen all-reduce SUM path; never
  overwrite the controller's old reduction payload while it remains live.
- Two u32 seen-mask words reset each product; four immutable u32 mask words
  describe G and GT demand including the local owner.
- Per-PE role/peer table and global pair-count table each use K u16 entries.
  Materialize exactly one owner row; the 35-row layout table is not PE runtime data.
- Phase witness uses `4 * K * 3` u16: setup G/GT and one apply G/GT, with global
  send/receive/error census. A nonzero fourth reduction component is folded into
  terminal error status. This is **not** a log of all full-solve products.
- Six three-word witness vectors retain setup input/middle/output and apply
  input/middle/output through host readback. They are not overwritten by reset.

The 96 B status/scalar reserve is 24 u32 slots, proposed as: state, epoch, kind,
purpose, phase, role, peer, expected_event, armed, sticky_error, local_send_done,
local_recv_done, completed_phases, completed_products, action_index,
readback_slot, terminal_status, max_epoch_seen, first_error_epoch,
first_error_phase, first_error_code, CSR_cursor, CSR_row, accumulator_bits.
CSR scratch needs beyond this reserve must be added before compile admission.
An abstract `expected_event` slot cannot authenticate arbitrary native task22
activations; that limitation remains a qualification blocker, not memory magic.

## Bounded bookkeeping addendum

The two scientific-scope local model steps in PLAN.md are already finished.
One further <=30 s non-spawning local bookkeeping step may derive this corrected
ledger and compare the existing E2/source hashes. It does not rerun models,
rebuild factors, execute arithmetic, or change frozen outputs. Documentation,
hash manifests and bounded Git publication remain inside the 21:15 UTC closure.
