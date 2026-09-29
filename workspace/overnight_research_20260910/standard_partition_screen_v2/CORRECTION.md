# Narrow PyMETIS qualification correction

The preserved v1 operation returned `RuntimeError('Caught an unknown exception!')` before producing software qualification evidence. It did not reach any tiny or source METIS partition call. Without a captured traceback, the precise failing line in that operation remains inferred from the source path rather than directly observed.

The pinned [PyMETIS v2025.2.2 C++ wrapper](https://raw.githubusercontent.com/inducer/pymetis/v2025.2.2/src/wrapper/wrapper.cpp) throws an `invalid_argument` pointer for an out-of-range `Options.get` index. The deliberate `_get(40)` qualification probe therefore requires a narrow exception contract matching that wrapper behavior.

Only these changes were made in the fresh v2 `partition_case.py`:

- The existing `ValueError` handling for `_get(40)` remains. At that single probe, exact type `RuntimeError` with exact message `Caught an unknown exception!` is also accepted. Other types, RuntimeError subclasses, messages and failure locations remain errors.
- The two existing failure handlers also capture `traceback.format_exc()` so future failures retain the precise call path and line.

The common module is byte-identical. The six cases, options, graph and wheel pins, objective checks, cardinality rule, budgets and partition call path are unchanged. No solver file was changed. V1 source and evidence remain intact.

## Local gate

`host/qualification-tests-v1/result.json`: **13 tests passed**. Tests cover both accepted exceptions, rejected messages and classes, valid-index failures, wrong API/default contracts, a missing bounds exception, main preflight failure before all partition calls, per-case failure traceback preservation, and exact source-delta confinement. All tests use fake APIs; actual PyMETIS imports, actual METIS calls and numerical solves are zero.

This is an offline gate only. It does not establish that the real pinned wheel will pass its later qualification or that any source partition is eligible.

## Source identities

- V2 `partition_case.py`: `d8f46429a4ae953eaf6885e64000783cc45d57f672f6d5255f9fce3e7826bf15`.
- V1 and V2 `partition_common.py`: `8c958b0f5a54ed712da3893ee9a95a6f288183a3139e9403d07af5cf1ea771ea`.
- Preserved V1 `partition_case.py`: `f39081d043176c8ad18cf2be1020e14d73d91854d29383b2d2a00b8cd7b28178`.
