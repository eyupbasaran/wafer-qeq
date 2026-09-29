# Independent SDK bridge harness review

## Decision and scope

GO for the frozen harness's prospective local protocol and value-quality audit, conditional on the separate actual compile admission and runtime custody checks. This review is local only. It does not establish that the new build has executed, that the full QEq solver is correct, or that a publishable improvement exists.

The two frozen checkpoint vectors are too close for the gamma117 value-quality test to establish numerical epoch identity. Report `numerical_epoch_identity_proven=false`. The two-invocation observation relies on authenticated code, exact per-epoch input/x histories, source/transpose identity and native invocation counters. A future separated-vector reset test would give stronger repeat-state evidence; it must be a separately specified experiment.

Reviewed source SHA-256:

| File | SHA-256 |
| --- | --- |
| `../contract.py` | `c077f96a9588258f532b182eb779b1bbaff107a0069cd72e490d53e1f028d6ec` |
| `../audit.py` | `ff632dedeece3639a2342fb002cf8da5be563f77dd8be61875413bab50ebc698` |
| `../driver.py` | `0d9b5d416a28b92a98ecae08ff7505f1d85adb9e07b8df4271bca3c0293ecc38` |
| `test_review.py` | `25647ceaf1cf93be683d3aaf4d8394d0195df95f33ac25d80d335936c08ae56e` |
| `capture-v2/result.json` | `96d5cc91139f8174e7774a92a95cf919e7a0d192a12d5bf862d62117ec0c68ac` |

Candidate source manifest: `4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8`. Fixture manifest: `91aebf9ea9e1af965279525bbfef04e0351d4ba6ac6ee3cb2ecca3b075b001c5`. Exact local oracle: `54dcdd815ffb7537ba2c7fbfdc67a2c143f3928c27c4921534787e95f71cc61e`.

## Numerical rule and its limitations

The local audit compares each of 6,000 output words to its exact rational dot product using

`|FP32 output - exact dot| <= 117/(2^24 - 117) * exact sum of absolute products`.

This is an absolute operator-error bound. It is not a requirement for bitwise agreement with the row-owned Neumaier implementation, a QEq stopping criterion, a charge-accuracy bound, or a guarantee of convergence. A separate QEq residual-risk diagnostic may screen these operator errors, but it does not turn this two-H experiment into a native solver convergence run.

For the SDK ordinary path, a conservative per-term rounding-depth bound is one multiplication, at most 75 local row additions, one north/south partial-sum addition, and at most 40 column-block contributions accumulated at the owner: `1 + 75 + 1 + 40 = 117`. The actual packed matrix has unique authenticated coefficient coordinates and at most 75 entries for a row within a column block. Source inspection covers `compute_north_fn`, `compute_south_fn`, `start_reduce`, and the west/east local reductions. This reasoning assumes correct single consumption of each coefficient and ordinary FP32 round-to-nearest arithmetic; fused multiply-add cannot increase this conservative bound. It is not an instruction-level proof of the generated machine code.

The frozen product-grid certificate and strict enlarged absolute-sum bound exclude nonzero subnormal intermediates and overflow under the assumed accumulation model. The audit uses exact integers/rationals for the acceptance inequality, not FP64-rounded thresholds. Independent decoding of 2,052 random/edge words agrees with `Fraction.from_float`; nonfinite and nonzero subnormal words are rejected. Signed zeros decode as exact zero, consistent with the frozen effective-input rule.

### Mutation finding: nearby epochs

Rounded exact-reference outputs pass. Zero outputs and a large finite corruption in either epoch fail. Swapping the two rounded-reference output arrays also passes:

| Quantity | Value |
| --- | --- |
| Exact effective input L-infinity distance | `7/16777216` = `4.172325134277344e-7` |
| Exact dot-product L-infinity distance | `1134275198991922473747/154742504910672534362390528` = `7.33008167113942e-6` |
| Swapped-output maximum absolute error | `7.372389646428716e-6` |
| Swapped-output maximum error / gamma117 bound | `0.008296336689044975` |

Thus the numerical test accepts a sufficiently accurate value even when it came from the other nearby epoch. It cannot independently reject this swap or establish reset/liveness. The tolerance and inputs remain unchanged. `capture-v1` preserves the failed review test that incorrectly expected swapping to be rejected; `capture-v2` records the corrected expectation and exact distances. Four independent tests pass in 0.663 test seconds, 0.8638815 runner wall seconds.

## Epoch, ownership and lifecycle checks

The expected statuses match the candidate state machine: one bridge start, two epochs, two native calls, two completed histories, and 14 collectives (BOOT and SETUP, then READY, INIT, three transpose phases and DONE for each epoch). Ordinary mode leaves compensation-specific counters zero. Per-owner native status has only indices 0/1/2/7/8/18/22 nonzero, with values `[epoch,1,1,1,1,1,8]`. Wrapper histories and the final working arrays match the second epoch.

All 1,000 owner mappings are checked against the independently parsed authenticated source plan. Owner is `40*y+x`; the input source for the column distribution is `25*x+y`. Four owners are local copies; the other 996 participate in source/destination transpose pairs. The three phases have 496, 496 and 4 sends and matching receives. Both epochs' exact row and x histories, packet source/epoch tags and local-copy poison values are checked. Output histories are copied after each native completion; final output/y arrays must equal the second history.

The host driver performs a closed one-session sequence with one start launch, input/config-only H2D, no matrix or expected-output H2D, exact initial/final read plans and one returned stop. Raw wire words are retained and independently decoded into the aggregate capture. Successful readback is explicitly insufficient without external source/ELF/receipt/ACK/fatal/process custody verification.

Matrix runtime reads cover nine fixed prefixes on every owner, not every matrix byte. Complete initialized arrays are checked separately in linked compute ELFs. The authenticated-source transpose-plan proof is not a direct ELF constant proof. Full runtime matrix persistence and authoritative physical placement remain unproven under the stated immutable-static-data fault model.

## Clocks and comparison interpretation

Every owner's ten local stages must advance in bounded modulo-48-bit order. Root BOOT, READY1, DONE1, READY2 and DONE2 stamps must advance, the final root end must equal DONE2, and only the root writes root-clock arrays. No absolute timestamps from different PEs are subtracted.

The common interval runs from root BOOT before broadcast through root second DONE before broadcast. It excludes initial BOOT reduction, final DONE broadcast, final history retention, host transfers and compilation; the first history copy is inside it. The native local intervals include both communication and arithmetic. Root lifecycle and local-stage orders are checked separately; same-root interleaving is not an additional frozen gate in this version. This limitation was communicated as optional future hardening, not silently patched.

The SDK seed0 partition was a measured engineering balance choice in the earlier retained experiment: maximum block NNZ 1,380 and low-memory endpoint 43,616 bytes, versus identity's 2,165 and 48,320 bytes. It is not demonstrated to be the best SDK partition. Current comparisons concern whole implementations, including partition, arithmetic order and instrumentation. They cannot isolate a causal partition advantage, establish superiority to a tuned SDK baseline, or claim full-solver/hardware performance.

## Required downstream evidence

Before any actual result is accepted, join this review to the exact source pins, fresh compiled initializer/source-plan/memory audit, actual compile receipt and ACK, exact runtime package, terminal runtime receipt/ACK, fatal/process checks, raw histories and local numerical audit. Preserve the distinction between value quality, protocol invocation observation, QEq diagnostic quality and native solver convergence.
