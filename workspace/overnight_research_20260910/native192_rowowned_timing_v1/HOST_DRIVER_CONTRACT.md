# Host driver offline gate

The host driver is ready for source/harness integration. The architecture agent confirmed the exact proposed ABI after the fake tests passed. This is not a device-source liveness review, compilation result or actual simulator result.

The unchanged native192 fixture authenticates all 7,180 coefficients, the 192 global RHS entries, and native input/output maps. `row_input_bits` derives directly from `global_rhs_bits[native_y_global_ids, rhs]`. A host-side equality check proves that transposing the two PE axes yields the existing authenticated native input bits. No numerical rounding occurs in this conversion.

Initial H2D contains the nine old matrix fields and the old output sentinel. Each of six epochs then uploads only `run_config` and `row_input_bits`. The driver never uploads `x_tx_buf`. Row input and config are echoed before and after the blocking `start` call. All host operations occur outside that blocking device interval.

The old native16 transfer checks remain. Full upper-16 bits are allowed only through the explicitly scoped u32 path for `run_config` and `row_input_bits`; matrix16 fields retain their original staging. All D2H buffers begin poisoned, and incomplete readback is saved before the exception propagates.

## Confirmed transpose ABI

`transpose_status[12]` order is epoch, mode, init calls, completed phases, sends, receives, diagonal copies, tag checks, committed values, callback count, local errors, native-start permission.

| Owner/call | Expected status |
|---|---|
| Mode 0 | `[epoch,0,1,0,0,0,0,0,0,0,0,0]` |
| Mode 1, diagonal | `[epoch,1,1,2,0,0,1,0,3,0,0,1]` |
| Mode 1, off diagonal | `[epoch,1,1,2,1,1,0,1,3,2,0,1]` |

Native x/y mode0 poison is exactly `-12345.25f32`; RX poison is `0xdeadbeef`. At destination `(x,y)`, received tag is `(epoch<<16)|(y+8*x)` and its three values are the authenticated native input bits. Diagonal owners and mode0 retain RX poison. INIT returns `[64,64*epoch,0]`; numerical phase results are `[28,28,0,28,28,0]`, and mode0 phase fields remain zero. Original wrapper outputs, including final phase2, remain unchanged.

Mode1 x must match the native-layout reference bit-for-bit. Native y uses the unchanged exact dyadic gamma34 gate. Repeated s/t output bits must also agree. Common root-clock intervals use the unchanged timestamp decoder and root/nonroot checks. No cross-epoch timestamp monotonicity is required because the timestamp counter is enabled/reset at each epoch.

## Evidence and identities

- `review/driver-tests-v1`: eight fake test groups pass, including all192 ownership mappings, phase reciprocity, every new status/packet lane,32-bit data staging, immutable row echoes, no native-x upload, repeated output checks, state/timestamp/numerical faults, no-op D2H, partial readback and stop errors.
- Full successful fake inventory:121 raw records,92,096 staging words,149 operations and306 progress-stage lines.
- `review/numeric-identity-v1`:17 AST identity gates pass for the original fixture/schema, exact numerical validator, gamma34, parameters, sequence and timestamp decoder.
- Driver SHA-256: `5bea3c5262504c5461d9a081cb3e0fc30b5e3e6262300b85ca40270ea34de921`.
- Test SHA-256: `8cd323d372c50348e95f761cabecf648f245093a67064bcf1dd8506ac2d784d9`.

There were no SDK, compiler, simulator or SSH calls. The tests do not prove the planned collective dispatcher or MP protocol will progress. Those require independent device-source review and the parent's bounded actual operation. Any later timing claim must include the paid device transpose and its collective/dispatcher overhead; subtracting separately compiled intervals does not certify an isolated transpose cost or a full-solver speedup.
