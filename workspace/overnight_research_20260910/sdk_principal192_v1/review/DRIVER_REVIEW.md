# Principal192 native driver review

2026-09-10. Reviewed the complete `simulator_driver.py` and adapted the preserved full-water mock test suite in this fresh namespace. No old file, SDK, SSH connection, compiler, simulator or physical device was used.

**Result: 12 tests passed; no material driver defect found.** This qualifies local orchestration/validation behavior under test doubles. It does not establish that the real SDK runtime or the sparse kernel completes correctly.

Reviewed driver SHA-256: `26e02b7bd0a3d658ba2a073f11eb805e8be3a0262828285b1a065980e75693cb`, identical before and after tests. The frozen fixture manifest digest was `e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1`.

Checks covered:

- Native 8-by-8, 192-row ownership and array shapes; matrix capacities 200/24/24. Independent loop indexing checked height-first column-major wire conversion, and 16-bit uploads used one scalar per 32-bit host staging word.
- Exact gamma34 boundary acceptance and rejection one representable value outside the bound. Deliberately altered FP64 reporting references did not affect exact-dyadic acceptance. NaN, infinity, subnormal, dtype, vector-bit and owner-map corruptions were rejected.
- One initial y sentinel, then s/t/s/t calls without resetting y between calls, four scalar outputs totaling 768 values, 31 raw records and 50 operations on success. Only matrix/input/sentinel arrays were uploaded; expected numerical answers were not uploaded.
- Initial echo order explicitly required `local_nnz`, `local_nnz_cols`, `local_nnz_rows`, then the remaining six matrix arrays, all before any entrypoint. All nine arrays were also echoed after the four calls.
- Every D2H staging buffer was poisoned; no-op readback and corrupted matrix/input/output returns failed. Partial readback retained the changed first word and untouched poisoned remainder.
- Constructor, load, run, transfer, entrypoint, receipt and stop exceptions were exercised. Post-construction failures called stop once, preserved capture and prevented later SpMV calls.

The successful mock outputs were constructed from the saved FP64 reporting reference, then subjected to the driver's exact integer gate. Source coordinates, coefficient bits and exact dyadic references require the separate independent fixture review; these mock tests do not replace it.

Evidence: [test source](test_native_driver.py), [test result](driver-tests-v1/result.json), [test log](driver-tests-v1/tests.txt). Scope remains an implementation diagnostic on a principal source-matrix slice, not a physical 192-atom system, full-water qualification, solver result or performance claim.
