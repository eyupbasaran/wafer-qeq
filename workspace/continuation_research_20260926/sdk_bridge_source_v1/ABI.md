# SDK continuous two-H source ABI

Applies to **candidate-v2**, which is uncompiled and unexecuted. All expected
values below describe the success contract; they are not observed device values.
All arrays are per PE, over logical shape `(25,40,extent)`; owner is `40*y+x`.
History arrays concatenate epoch 1 then epoch 2 along the final dimension.

## Inputs, results and immutable data

- Host writes exactly `input_bits: u32[6]` and `run_config: u32[2] = [1,0]`.
  Each epoch supplies three seed-0 row-owned input words. Use the authenticated
  `sdk_bridge_fixture_v1/fixture-v1/inputs.npz`; its SHA-256 is
  `b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880`.
- One exported `start()` internally runs ordinary epochs 1 and 2. There is no
  intervening host upload/readback or second host launch. Signed zeros are
  canonicalized to +0 on device; these actual inputs contain no negative zeros.
- `output_history_bits: u32[6]` contains both output triples. Reshape/slice into
  `(25,40,3)` per epoch. Each triple is copied before its DONE reduction. All
  6,000 words need the independent exact-dyadic numerical acceptance.
- `row_history_bits: u32[6]` retains selected/canonical input triples.
  `x_history_bits: u32[6]` retains actual native x inputs after the existing
  device row-to-column transpose. For each epoch and PE, those three words
  equal seed-0 input indices `3*(25*x+y)+j`; no direct native-x upload is allowed.
- The nine immutable matrix symbols and all 1,000 initializer modules are
  unchanged. Matrix semantic validity and ownership require full independent
  initialized-ELF verification, not merely passing scalar guards or prefixes.

## Historical fields versus retained working fields

The following histories preserve both epochs; shapes are in the manifest's
`extra_exports`. The original fields remain useful but represent **epoch 2 only**
on success: `row_input_bits`, `x_tx_buf`, `y_local_buf`, `output_bits`,
`native_status`, `wrapper_status`, `body_status`, `transpose_status`,
`transpose_received`, `transpose_phase_results`, `transpose_init_result`,
`ready_result`, `done_result`, and `time_words`.

For epoch `e` in {1,2}, let `d = (40*y+x == 25*x+y)` and `r = (x==39 and y==24)`.

| Historical export | Extent | Expected epoch slice |
| --- | ---: | --- |
| `native_status_history` | 48 u32 | 24 words: positions `[0,1,2,7,8,18,22] = [e,1,1,1,1,1,8]`; all others zero |
| `wrapper_status_history` | 24 u32 | `[1,e,2,0,r,r,1,1,1,0,e,e]` |
| `body_status_history` | 8 u32 | `[1,1,1,0]` |
| `transpose_status_history` | 24 u32 | `[e,0,1,3,!d,!d,d,!d,3,2*(!d),0,1]` |
| `transpose_init_history` | 6 f32 | `[1000,1000*e,0]` |
| `ready_history` | 6 f32 | `[1000,1000*e,0]` |
| `done_history` | 6 f32 | `[1000,1000*e,0]` |
| `transpose_phase_history` | 18 f32 | `[496,496,0,496,496,0,4,4,0]` |
| `transpose_received_history` | 8 u32 | If diagonal, four `0xdeadbeef`; otherwise tag `(e<<16)|(3<<10)|(25*x+y)`, then that epoch's three native x words |
| `time_history_words` | 12 u32 | Two root-only six-word READY/DONE timestamp pairs; other PEs zero; each stored word <=65535 |

Additional retained checks: `epoch_config == [2,0]`, `run_config == [1,0]`,
`cumulative_errors == [0]`, `precheck_result == [1000,1000,0]` (the new setup
receipt, not the old per-call MAX receipt), `q_column_bits` all `0xdeadbeef`,
and all q-ready fields zero. q-column storage has no per-epoch historical copy;
the wrapper checks every word before each DONE and propagates any error through
that collective. Neither this check nor histories imply full memory persistence.

## Session counters

`bridge_lifecycle: u32[4]` must be `[1,2,2,0]`: one start, two completions,
last completed epoch 2, zero errors. `bridge_status: u32[24]` must be:

```text
[1,1,0,2,2,2,1,2,2,2,6,2,r,r,27,2,0,2,14,0,6,1,2,1]
```

Indices mean: 0 started; 1 terminal; 2 cumulative error mirror; 3 final IDLE;
4 last completed epoch; 5 completion count; 6 setup admissions; 7 READY
callbacks; 8 native entries; 9 native completions; 10 saved output words;
11 DONE callbacks; 12 root start markers; 13 root end markers; 14 ABI version;
15 final internal epoch; 16 ordinary mode; 17 historical captures; 18
collective invocations; 19 unexpected Q_READY callbacks; 20 selected input
words; 21 static-guard calls; 22 message-passing initializations; 23 policy ID.
Fourteen collectives are BOOT + SETUP + two times
(READY + TRANSPOSE_INIT + three transpose-phase agreements + DONE).

Require the exact counts and both output histories. A failure may still produce
a terminal marker, epoch 2 or two DONE callbacks without two native products;
those fields alone cannot establish success. The old one-chi checker is not
compatible with this ABI without a separately reviewed adaptation.

## Clocks

`root_time: u16[6]` is nonzero only at `[24,39]`: BOOT root-before-broadcast
through the second DONE root-before-broadcast. It includes device setup,
transpose/reset/native work, both output copies, intervening agreements and
first-epoch history retention. It excludes initial BOOT reduction, final DONE
broadcast and post-broadcast final history/checks, host transfers and compilation.
The final root stamp is the same `t1` used by the second per-call interval.

`bridge_time_words: u16[30]` holds ten local timestamp triplets on every PE:

```text
t0 setup begins              t1 static guards finish
t2 setup admitted            t3 first epoch begins
t4 first native entry        t5 first native callback
t6 second epoch begins       t7 second native entry
t8 second native callback    t9 terminal local DONE callback/history complete
```

`t4-t3` and `t7-t6` include wrapper preparation and row-to-column transpose;
`t5-t4` and `t8-t7` include ordinary native communication **and** arithmetic.
They are not the current row-owned kernel's separate distribution/row phases.
Decode 48-bit little-word timestamps with explicit wrap handling. Do not sum
different owners' maxima as an observed total or compare unsynchronized absolute
timestamps across PEs. Per-call historical root READY-to-DONE intervals are
secondary diagnostics; the continuous root bracket is the primary paired scope.
