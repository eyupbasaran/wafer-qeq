# SDK ordinary-SpMV bridge: feasibility and minimum scope

26 September 2026. Source inspection only. No candidate, driver, control,
numerical reference, test, compilation or runtime was created or executed.

`F` below denotes `continuation_research_20260912/full3000_operator_v1/`;
`G` denotes `continuation_research_20260926/operator_harness_v1/`.

## 1. Existing build: two sequential ordinary calls are blocked

**The retained seed-0 build cannot accept ordinary epoch 1 followed by ordinary
epoch 2.** Its exported wrapper fixes modes to `0,1,1,0` for epochs 1–4 and
requires `epoch == last_completed_epoch + 1`
(`F/partition_candidate_v1/source/kernel.csl:212–217`). Epoch 2 with mode 0
records a sticky error. Skipping to epoch 4 or reusing epoch 1 also fails.
The relevant private lifecycle state is not an exported reset interface.

The driver, protocol checker and controls are separately pinned to one chi
call: `permutation_known_answer_v1/driver.py:29,59–75,147–164`,
`protocol_validation.py:37`, and `permutation_ordinary_runtime_remote.py:45,151`.
Changing a vector file alone is therefore neither executable under those gates
nor sufficient to qualify a new operation.

The underlying ordinary SpMV module appears structurally reusable after a
wrapper change:

- `prepare_body` calls `reset_hq`, resets wrapper/body/transpose state and
  replaces the old native x input (`kernel.csl:293–321`).
- `hypersparse_spmv/pe.csl:2216–2226` clears native status, poisons q-column,
  packet and output storage, and installs the new epoch. Ordinary mode leaves
  q-column storage poisoned; it consumes streamed x chunks instead.
- `zero_out_flags_and_data:1728–1807` resets ordinary transport flags, restores
  working row indices, and zeros final and north/south partial sums.
  `init_task:1810` reinstalls train counts, column cursors and buffer ownership.
  `start_reduce:798` overwrites valid east/west payload extents and offsets.
- Ordinary completion checks retired reset/transfer paths before its callback
  (`post_processing:675–707`); wrapper DONE advances persistent completion
  counters and releases the host command stream (`kernel.csl:540–549`).

This is source-level support, **not a successful repeated-call observation**.
Two separate fresh simulator sessions, each ordinary epoch 1 with a different
input, are a possible source-preserving fallback after a fresh gate/driver.
They would not test resident reuse or match a continuous two-H cost. Adding
unwanted Kahan calls solely to reach ordinary epoch 4 is not a useful bridge.

## 2. Exact geometric-to-seed-0 input mapping

Use u32 word gathers, never numerical casts. Let `g_new_to_old` and
`g_old_to_new` be the geometric mappings in `G/fixture-v1/initialization.npz`;
let `s_new_to_old` and `s_old_to_new` be the seed-0 mappings in
`F/partition_candidate_v1/permutation.npz`. For epoch e = 0,1:

```text
q_geo_raw = inputs.input_bits.reshape(1000,6)[:,3*e:3*e+3].reshape(3000)
q_original_raw = q_geo_raw[g_old_to_new]
q_sdk_raw = q_original_raw[s_new_to_old]
q_sdk_raw == q_geo_raw[g_old_to_new[s_new_to_old]]
row_input_bits = q_sdk.reshape(25,40,3)
```

The SDK wrapper expects rows `3*(40*y+x)+j`. Its existing device transpose
delivers native x words `q_sdk[3*(25*x+y)+j]`, i.e. the three-word segment of
the 75-column block owned by x (`protocol_validation.py:43–58`). Do not upload
`x_tx_buf` directly or bypass this conversion cost. The final SDK output is
again row-owned: convert to geometric order with
`y_geo_bits = y_sdk_bits[s_old_to_new[g_new_to_old]]`.

`G/prepare.py:190–207` already constructs q55/q48 by the opposite mapping from
the seed-0 checkpoint; `G/audit_fixture.py:48–58` checks that relationship.
Consequently the raw bridge should recover the pinned checkpoint q55/q48
byte-for-byte. A future bridge should explicitly verify both bijections and
that round trip. The current two-H transport canonicalizes either signed zero
to positive zero. Preserve raw words for provenance, then apply that same
canonicalization to the effective SDK inputs and bind it explicitly.

Relevant immutable identities:

- Geometric fixture manifest: `c42a4aabb141ab81247bdc568d766f5694e326624c22f73de4c6623a91dddd14`.
- Geometric initialization: `a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b`.
- Seed-0 permutation: `0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182`.
- Original frame997 H32: `762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421`.

## 3. Numerical rule: reusable depth, new input certificates

The **gamma117 derivation can be reused** if ordinary arithmetic, unique
packing and the 75-column/40-PE geometry stay unchanged: one product rounding,
at most 75 block-row additions, one directional merge and at most 40 owner
additions (`F/NUMERICAL_GATE.md:53–69`; `permutation_ordinary_plan_v1/PLAN.md:33–64`).
Different signs or cancellation do not alone require a new depth bound.

The old chi/probe references and their certificates **cannot** be reused for
q55/q48. `numerical_oracle.py` pins those inputs and labels (lines 133–164,
223–225, 255–262); the permutation audit checks their exact vector identity.
Create a fresh prospective oracle for the actual two vectors: all 6,000 exact
dyadic dots and absolute-product sums, input/product quantum >=2^-126 and strict
error-enlarged sums below maximum finite FP32. The existing exact-integer
algorithms are reusable; their vector-dependent results must be recomputed.
Keep `abs(error) <= 117/(2^24-117) * sum(abs(products))` only if those assumptions
pass. This review has not evaluated those certificates. If they fail, the old
relative-error argument is insufficient; do not silently enlarge its tolerance.

Do not require the SDK's ordinary partial sums to match the geometric Neumaier
bit pattern. Apply a prospective common numerical-quality criterion to both
outputs while retaining each existing audit's identity. A gamma117 operator
pass does not establish the QEq residual/charge/neutrality endpoint.

## 4. Timing and the minimum meaningful implementation

| Interval | Included | Excluded / mismatch |
| --- | --- | --- |
| Retained SDK READY-to-DONE root | READY broadcast; preparation/reset; row-to-column transpose and its agreements; ordinary SpMV and partial-sum routing; DONE reduction | Static PRECHECK, READY reduction, final DONE broadcast, host transfers; one H only |
| Current common cold-root | Initial BOOT broadcast; setup and agreement; both H calls and intervening agreements; final DONE reduction | Initial BOOT reduction, final broadcast tail, all host transfers |
| Current local H intervals | Input check/reset, READY reduction/broadcast, transport, checked rows and completion through local DONE callback | Local clocks have start skew; include a DONE broadcast tail absent from SDK root interval |

SDK hooks are `kernel.csl:415–430`; preparation follows READY at 455 and native
entry at 503. Current hooks and lifecycle are
`prevalidated_executor_v1/candidate-v1/dense/source/kernel.csl:411–460`.
SDK ordinary mode has no Q_READY timestamp; its exported clocks do not isolate
pure SpMV. Summing two SDK root intervals would remain a sum of per-call
intervals, not the observed cold two-H makespan. A bracket across separate host
calls would additionally include host gaps.

**A truly matched primary bracket therefore requires recompilation.** The
minimum useful design is one fresh wrapper around the retained ordinary module:
preload both three-word row inputs, run two ordinary epochs internally with
the existing reset/transpose/completion paths, preserve both output vectors,
and record one common startup-to-final-consensus bracket. Keep input/matrix
identity, numerical rule, readbacks and custody explicit in one new driver/gate.
Retain the native SpMV algorithm and matrix initializers; changing the wrapper
need not become a new partitioning or arithmetic project.

For fair comparison with the prevalidated pair, state the same immutable-plan
trust policy and charge all actual device setup/reset/conversion work. The old
SDK wrapper's exhaustive static PRECHECK is currently outside its clock and
runs on every call; it cannot be silently ignored in a cold-total comparison.
Use the authenticated all-owner initializer proof for the matching static
admission policy, or retain and charge the scan while clearly disclosing the
extra validation work. Fresh memory/initializer admission is required after
wrapper recompilation; old compiled-fit evidence does not cover added state.

Recommendation: build this one meaningful established-baseline bridge after the
current pair, rather than run two separate fixed-input validations and describe
their sum as matched performance. It would still be an operator comparison;
the accepted full-solver comparison remains the next scientific requirement.

## Inspected source identities

- SDK wrapper: `7fd006de0a7ab0593714f1b61cb991eb5a9abc5be44d50cae379d02ed08427bb`.
- Ordinary/Kahan native module: `cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b`.
- Retained one-chi driver: `926d3a58531b87a79df3c046995bb9235c1a8c8a48ca67ccddb28512d747c618`.
- Existing numerical-oracle implementation: `b055875145bb18517538140ab56be4765cd6860aed9ce3217fbcf02f67445ecc`.
