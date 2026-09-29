# Independent prelaunch source review

Verdict: no blocking defect found in the reviewed runtime derivation,
preparation, inherited control path or finalizer. This is a local source review,
not confirmation that compilation, runtime preparation or native execution has
succeeded. No remote action or scientific model was executed for this review.

Reviewed identities:

- `derive.py`: `054827acd3f9766bf6c27826261acbcb44ca06733b2f5b58b36c91119f5948bb`
- `prepare_runtime.py`: `6f88883d7e6b9a29c1b1e58fca4878d72d96dc8f5dfd01894a4396cc74ddf69d`
- `finalize.py`: `cdeb75c8a4ea808b59a7d7d56c5406936d7057bb860e130a488007c65d9daa61`

## Verified source properties

1. The actual successful compile receipt is required before driver generation.
   Preparation binds that same receipt to the derived driver, authenticated build
   files, compile records, runtime provenance and acknowledged predecessor
   (`prepare_runtime.py:124-180`). The complete build inventory is closed and
   rehashed. Memory and initializer checks are replayed locally and again remotely.

2. The geometry and parameters match the compensated compile: 3000 rows and
   columns, 40 by 25 PEs, three owned output words, 75-column bands, 120-row
   local capacity, 1380 local nonzeros and fabric offset (4,1). The runtime
   requires 1000 compute images, the actual compiled static end at or below
   48128 bytes, and the exact 3,108,000 checked initializer elements. There is
   no matrix H2D or compiler invocation in the runtime path.

3. The numerical derivation changes only the compile-receipt constant;
   numerical function ASTs must remain identical (`derive.py:73-78`). Matrix,
   q55, permutation, protocol and transfer helpers remain pinned. The existing
   generic custody labels are intentionally retained, so the independent raw
   capture auditor remains compatible.

4. Bounds are consistent across layers: runtime 5400 s, runner 5580 s, outer
   child wait 5640 s, SSH transport 5880 s and overall deadline 6300 s
   (`prepare_runtime.py:63-64,99-101`). The inherited support has bounded
   process-group termination, one SDK process, log limits and no retry.

5. The new runtime job and namespace are substituted in both launch and ACK.
   Before launch, the exact preceding compensated compile must be received and
   its shutdown request cleared. ACK verifies complete local custody, the exact
   remote receipt and terminated runtime, then performs the received transition
   and cancels the guard countdown. It preserves other job records and does
   not require scientific success.

6. Finalization rechecks frozen sources and helpers, re-verifies the complete
   returned receipt, requires the exact successful ACK, independently replays
   raw protocol/array aliases and then runs the unchanged numerical audit
   (`finalize.py:19-48`). Its result explicitly denies full-solver, actual device
   stopping, general SpMV and performance qualification.

## Remaining prelaunch conditions and interpretation

Actual compile success, complete retrieval and ACK are still mandatory. The
actual derived driver/custody tests must pass before runtime preparation;
`prepare_runtime.py:187` requires their prospective capture. The reviewed
control-tests-v2 capture already records a bounded successful local test run.

The finalizer is intentionally a successful-readback finalizer: it rejects a
timeout or failed readback before numerical evaluation. Such a result must be
reported through the preserved runtime operation and receipt/ACK evidence,
without treating the absence of a numerical audit as a numerical failure.

The 5400-second cap is fixed prospectively. Neither a timeout nor one passing
q55 product establishes solver performance, deadlock or publication novelty.
