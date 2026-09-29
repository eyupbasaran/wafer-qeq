# Source and actual-ELF diagnosis of retained legacy ordered Hq

## Finding

The full resident controller always calls physical mode zero, the accurate
SDK-derived parallel-Neumaier operator. It still contains an unreachable
`Q_READY` dispatch into the legacy ordered-Kahan engine. Removing this specific
entry is a justified source simplification. Its eventual linked memory saving
cannot be certified from existing source and debug metadata alone.

The source argument applies to both the frozen ABI28 3,000-row kernel and its
dimension-adapted ABI29 CHO105 kernel. The object and instruction observations
below are from **all 35 actual ABI29 CHO105 ELFs only**. No ELF exists from the
failed full ABI28 compile, so no actual ABI28 allocation is inferred.

## Reachability and live paths

- `pilot_launch_h` records a logical Hp/Hq purpose but sets `run_config[1]=0`.
- `start_operator` rejects a nonzero physical mode, and writes
  `epoch_config[1]=0`.
- `barrier_done` calls `spmv_mod.start_h(..., 0)` after row-to-column transpose.
- No statement ever assigns `wrapper_phase=Q_READY` (value 8).
- `native_q_ready` records an error; it does not enter Q_READY.
- Nevertheless, `barrier_done` retains a `Q_READY` arm calling `begin_carry`.

Under the frozen call contract this arm is unreachable. The actual true-Hq
checkpoint remains live: it projects q, launches the same physical mode-zero
operator, forms the true projected residual and applies unchanged stopping
requirements. That checkpoint must not be deleted or replaced.

The unreachable ordered-only source includes `gather_chunk`, `begin_carry`,
`compute_block`, `begin_west_receive`, `commit_and_return`, `complete_hq`,
`hq_tag`, and its manual-DSR arithmetic `hq_add`/`hq_multiply`. Physical-mode-one
arms are also present in shared task functions. The current parallel-Neumaier
path uses `compensated_add`, not those manual-DSR helpers.

Shared live components must remain: north/south trains, east/west reduction
tasks and their buffers, row scratch, Neumaier correction arrays, output
validation, native status, actual completion checks and row transpose. The
names `hq_error` and `hq_regular` also serve the live mode-zero validation path.
`hq_phase` participates in reset/start validation. Names alone are insufficient
grounds for deletion.

## Actual retained objects

Every actual CHO105 compute ELF contains:

| Object(s) | CHO105 bytes | Source-projected 3,000-row bytes | Qualification |
|---|---:|---:|---|
| `spmv_mod.hq_packet` | 124 | 964 | Ordered numerical state, but reset still writes it |
| `spmv_mod.hq_epoch` | 4 | 4 | Tag state; reset writes it |
| `spmv_mod.hq_rx_armed`, `hq_tx_armed` | 4 | 4 | Ordered traffic state; reset writes it |
| `spmv_mod.arith_left/right/result` | 12 | 12 | Ordered manual-DSR arithmetic only |
| `spmv_mod.hq_phase` | 4 | 4 | Shared reset/start guard; preserve |
| `q_column_bits` | 84 | 300 | Legacy gather storage, currently exported poison observation; preserve contract |

The first four rows total 144 CHO105 bytes and 984 source-projected full-system
bytes. They are not a promised saving from deleting one entry branch: reset
stores remain and the compiler decides whether dead state can be eliminated.
The q-column array remains part of the current readback and validation contract.
The first branch-only candidate intentionally edits none of these definitions.

There is no standalone `h_mode` object or named function symbol for the ordered
functions above in any of the 35 ELFs. **That does not establish their code is
absent.** The ordered code is inlined into larger functions. In a maximum-memory
owner, `barrier_done` alone occupies 13,732 bytes, including the full controller
and other live bridge work; this entire size is not removable.

## Instruction-source evidence

`legacy_code_attribution.py` parses the authenticated ELF's compressed DWARF4
line table locally. Each of the 35 images contains 1,536 unique instruction
bytes attributed to the deleted dispatch, ordered-only function bodies and
the ordered packet-reset line. The preserved capture records every interval,
source line and address. In particular, line records attribute actual code to
`compute_block` and its manual arithmetic, despite the absence of standalone
function symbols.

This demonstrates retained legacy-source instruction attribution. It does not
prove a 1,536-byte compiler delta: inline helpers may be attributed elsewhere,
debug lines are not a semantic partition of machine code, live reset stores
are included, and recompilation changes layout and optimization. No machine
disassembler, compiler or simulator was executed in this diagnosis.

Capture SHA-256:
`20b6be52af73ccb9b17838c356cf9e521872d8812f85c3f23fbdfd1e41229111`.

## Action taken and honest limit

At root's request, a fresh local source-only ABI28 candidate now removes only
the 11-line unreachable Q_READY block. It is under
`../sdk_resident_pruned_v1/candidate-v1`. All other source bytes and scientific
requirements are unchanged. Twelve local tests passed; independent source
review is separate. No remote operation occurred in this task.

This is more concrete than changing rectangles, because the unused entry is
identified in source and its retained code is visible in actual ELF debug
metadata. Available evidence still does not show enough verified free memory
for a 3,000-row resident compile. A bounded root-owned compile, if chosen, tests
that hypothesis; it would establish neither a full solve nor a research gain.
