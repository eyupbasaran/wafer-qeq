# Linear-q preparation gate

Ready for root's manually authorized actual launch. No actual source dataset, candidate sequence, reference, VM or simulator operation was run by this agent. Old evidence and arithmetic sources are unchanged.

Ten tiny/source/fake-loader groups passed once under the original10second watchdog:1.1904903999820817seconds whole-child wall,1.109375seconds CPU, known termination, exit0; test body0.746seconds. Receipt `tests-v1/result.json` SHA256 `5cad86a03fce982bb1cbbd3b57c8ea7f2377d0093998fbd347a0069995d45635`. Root additionally reported six independent scalar-oracle/history groups passing in0.2036333seconds wall/0.171875seconds CPU at `../root-tests-v1`; these are separate preparatory costs, not actual source-solve work.

Frozen additions/changes:

- `driver.py`: `764aceb0b86b838734bbf8128999ef8398da57e8e7d94f451a7eeea427d31a22`
- `predictor.py`: `aca7d1f7e8e35a961eca4c6987511f4d6fd09f489adc4a75662c77b533d3e199`
- implementation `PLAN.md`: `ad682f222011e36d94582a79119c143433d50d198e86ebba032e098ea138e31b`
- `test_candidate.py`: `f2b557e7de2cbdce149d1cc05234758f68c25a946f4feb7f6039ed1bd142bf8c`
- authoritative experiment `../PLAN.md`: `493f89e1fcb37140671bfc6dc5e16e91b6189af44b7b847bfbb7aada0e372412`

Core, Kahan and blocked helpers are verified byte-exact copies with their pins in the implementation plan. The complete driver-only source diff is saved as DRIVER_DIFF.patch; predictor.py is the new isolated state helper. No core numerical operation, paid initial check, threshold, recurrence or checkpoint rule changed.

The driver integrates prepare/commit around the unchanged core call, pins the preselected sequence, retains core counters separately, and records external predictor/history costs. It uses110seconds internally within the existing120second outer limit. The sole safety addition beyond predictor integration is a post-final-serialization resource check, with explicit failure sidecar/exit2; a nominal result alone cannot establish completion.

Tests exercise exact copied arithmetic, initial projection/compensated checks, immediate zero-update acceptance, full20frame fake-loader own-history progression, exact FP32 predictor bits, signed values/no aliasing, invalid dtype/shape/nonfinite history, cap/breakdown without commit or continuation, pre-core overflow stopping before a third invocation, closed input schema and post-serialization cap failure. Independent scalar-oracle tests additionally distinguish overflow from a widened expression and verify exact20frame history/arithmetic accounting.

History data capacity is two owned FP32 vectors,24,000bytes forN3000, not a peak-memory claim. Old history is released before allocating a replacement; each online return is copied exactly once, including the last. Prediction creates one named incoming buffer; subtraction reuses that buffer. Core/trace/NumPy validation allocations and Python metadata are explicitly outside the history data ledger. Input-copy and history-copy counts are separate; pointer rotation adds no array copy. No preceding experiment's charges or references are loaded.

Root must require complete process/outer/source-identity gates and independent fixed-quality saved-output auditing before reporting accepted-solve savings. A predictor overflow is preserved as a failed pre-core preparation, not relabeled a successful or attempted core solve. Linear-q is an ordinary control, not a novelty or device-performance result.
