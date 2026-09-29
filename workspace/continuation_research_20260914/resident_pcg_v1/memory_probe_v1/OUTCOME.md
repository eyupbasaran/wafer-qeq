# Paired memory diagnostic: code growth dominates

The approved paired-v1 operation completed through one SSH connection. The
baseline compiled; the PCG pilot failed during linking. All eight selected-owner
object snapshots were preserved. Their comparison identifies substantial PCG
control-code growth. It does not establish a resident solver, a speedup, final
pilot SRAM use, or a publishable scientific result.

## Execution and custody

- Baseline compiler: exit 0, 83.748 seconds.
- Pilot compiler: exit 1, 84.639 seconds, PE memory placement errors.
- Both compilers: no timeout; known terminated; no surviving descendants in the
  independent process-supervisor records.
- Total transport and retrieval: 200.328 seconds. These are orchestration
  durations, not device-performance measurements.
- One SSH; exactly two ordered compiler invocations; zero runtime sessions,
  scientific entrypoints, retries, cleanup operations or shutdown requests.
- 3,092 files fully retrieved and verified. Receipt SHA-256:
  `9ff9a02d7007c90b7c6e46eb6741e85f6fd480ee1e61461531f9a496a5f4d05c`.

The baseline's four selected matrix payloads, allocated-section addresses/sizes
and static endpoints exactly match the previously qualified full-grid baseline.
The endpoints are 41,648 / 43,392 / 43,616 / 42,256 B for owners 0/41/519/999.
This supports using this selected-grid diagnostic for the measured comparison.
It does not qualify execution of the inert stub grid, which must never run.

The outer result `PASS_COMPLETE_RETRIEVAL` means evidence retrieval succeeded.
The operation status `PASS_PAIRED_OBJECT_SNAPSHOTS_ONLY` means the four-owner
raw-object capture is complete. The pilot compiler still failed. No pilot
compute ELF or linked endpoint is available. The stderr names failed object
paths corresponding to captured owners 0 and 519; it does not provide a
per-owner linked overflow count for the four selected owners.

## Measured raw-object deltas

All numbers below are bytes in coherent ELF ET_REL snapshots. The exact same
nine matrix-array payloads establish each baseline/pilot owner pair.

| Owner | Baseline raw .text | Pilot raw .text | Code increase | BSS increase | Initialized-data increase | Total allocated increase |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 24,584 | 39,784 | 15,200 | 1,748 | 28 | 16,976 |
| 41 | 26,248 | 41,448 | 15,200 | 1,748 | 28 | 16,976 |
| 519 | 26,452 | 41,700 | 15,248 | 1,748 | 28 | 17,024 |
| 999 | 25,176 | 41,492 | 16,316 | 1,756 | 28 | 18,100 |

Code accounts for about 90% of the added raw allocated storage. Task-table
sections do not grow. Initialized storage changes by 4 B in .data and 24 B in
.data.lo. Raw allocated totals rise from 40,842--42,802 B to 57,818--59,826 B.
Those totals are not linked SRAM endpoints and must not be subtracted from
49,152 B to claim a measured final overflow. The successful baseline itself
shows that raw-object sums and linked endpoints differ.

The local inspector records matrix-section relocation safety as unverified:
the raw arrays match, but post-link coefficient identity cannot be certified
from these objects alone. Snapshot coherence also does not establish that the
compiler could never subsequently modify an object.

## Where the extra code appears

The emitted `barrier_done` body grows by 12,772 / 12,772 / 12,800 / 13,968 B
across owners 0/41/519/999. This accounts for 84--86% of code growth. Its pilot
body is 16,588--17,912 B. The pilot state machine and its helper calls enter
through this callback.

Native SpMV function sizes are essentially unchanged. The earlier possibility
of a greatly enlarged `reduce_mod.f_state_entry` body is unsupported: it grows
by zero on three owners and 12 B on owner 999. Function sizes do not by
themselves establish byte-identical instructions or unchanged runtime behavior.

`pilot_reduce` already has a 464--612 B emitted body. Its raw text relocation
references number one on nonroot owners and two on the root, versus 18 source
callsites. This supports investigating the helper's compilation/inlining;
relocation counts alone do not classify every callsite or prove duplicated
instructions. No instruction-size saving from forced outlining has been tested.

## Data-accounting correction for the next gate

The planned named pilot arrays total 1,740 B in source. In these objects,
`pilot_clock` (6 B of scratch) is emitted only on root owner 999. The named
planned backings therefore total 1,734 B on owners 0/41/519 and 1,740 B on 999.
Four additional two-byte pilot scalars (`pilot_phase`, `pilot_armed`,
`pilot_divs`, `pilot_roots`) are emitted on every selected owner. No emitted
`pilot_*` pointer objects were found in this audit. These named quantities
must remain distinct from total section deltas and layout padding.

The preserved prospective linked-pilot audit expects `pilot_clock` on every PE.
That requirement needs a narrowly reviewed correction before a future linked
gate: this scratch is used only on the root. Preserve all exported observation
arrays and their full extents. Do not silently relax the SRAM reserve or remove
correctness observations. No existing gate was changed in this operation.

## Updated next step

1. Investigate emitted code inside the expanded callback and test one explicit
   outlining change at a time. A fresh `noinline pilot_reduce` variant is a
   reasonable first ablation; it is not a prediction that the pilot will fit.
2. Preserve arithmetic order, FP32 operations, collective ordering, asynchronous
   lifetimes and the observation ABI. Evaluate new call-stack/spill costs as well
   as .text size. Do not remove live communication scratch to gain space.
3. If outlining has little effect, revisit the state-machine/helper structure
   using measured instruction attribution. Small array trims are a secondary
   target given the size of the measured code growth.
4. Require a fresh full-layout linked-memory gate and numerical/protocol audits
   before any solver or performance claim. Four-owner fit alone is insufficient.

The approved two-compilation operation is complete. No further compilation or
SSH retry was made. The new guard job is `awaiting_results`, automatic shutdown
is not armed, and the VM was left running. The previous failed compile receipt
was acknowledged only after the new durable guard job had begun; all old files
remain preserved.

Evidence: `paired-v1/result.json`, `paired-v1/retrieved/logs/`,
`paired-v1/retrieved/baseline/baseline-footprints.json`, and
`object-audit-v1/result.json`. The bounded offline audit passed in 0.236 seconds;
its launch record is `object-audit-launch-v1/result.json`.
