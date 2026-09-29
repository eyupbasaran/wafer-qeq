# Independent resident FP32 harness review

Verdict: **no remaining concrete prelaunch blocker in the reviewed harness and input-isolation code**, conditional on the separate core numerical review, frozen preparation identity, and the parent maintaining the aggregate preparation/test/audit budget. No source preparation, source trajectory, SSH, compiler or SDK operation was performed in this review.

## Scope and identities

Read the approved `resident_fp32_stopping_plan_v1/PLAN.md` completely. Reviewed source snapshots:

- `screen.py`: `45307ebc5eaaf885d764a7db8e2e9d934c887a038be0bae51ac082515e1da398`.
- `prepare.py`: `aa51c10e682d523597a587e834e2d59cd319103091a0ae05cc1ca517b27df465`.
- Core used by the synthetic harness tests: `588df1bcf1d6f60b4be1baaa8d92432cfe79660b4a12cdb48d7e0e9799021ffe`. This note is not the independent numerical-core qualification.
- Independent tests: `test_harness.py`, SHA-256 `5b77b226e7a9621ec71fee8ea0c20421942324c3cff062ce8d5564000ce84a1a`.

## Checks and corrections

The parent corrected the following findings before the final test run:

1. Ordinary programming/schema `ValueError` is no longer promoted to a scientific breakdown. The explicit `core.NumericalBreakdown` and `FloatingPointError` paths are distinguished from infrastructure failures. The returned `ITERATION_CAP` status is accepted unchanged as a scientific outcome.
2. Child CPU accounting includes interpreter/import work. The batch reads Windows `GetProcessTimes` from the still-open process handle after known termination, rather than using only the time measured inside the solver function. The child itself guards absolute process CPU time.
3. A final negative CPU/wall/shared balance cannot be labeled complete. A preflight failure now preserves a batch receipt without launching a child.
4. The child launch no longer uses the `Popen` context manager, whose implicit exit wait could become unbounded after an ambiguous kill/reap. The explicit path records the PID, kill/reap errors and termination ambiguity, then stops the batch. It does not claim cleanup succeeded when it is unknown.

The isolated bundle has exactly three files: its manifest, the preserved H32 CSR archive, and a fresh input archive with only `chi`, `B`, and `w`. All vectors are finite FP32; the fixed source dimensions/nonzero count and positive Jacobi `B=w` are checked. The preparation extracts only the three named arrays from the older mixed evidence archive. The solver and core do not reopen the preserved preparation, H64 coefficients or reference charges. This is an inspected data-flow restriction, not an operating-system security sandbox.

The batch has two fixed ordered case IDs, no retry loop, one process per case, strict source/bundle identity checks, a 90-second allowance bounded by the remaining 240-second CPU/wall balances and the preserved 757.0021424980223-second source ledger. A numerical cap or explicitly classified breakdown may admit the second prespecified arm; a missing result, mismatched identity, timeout, unknown CPU measurement or termination ambiguity cannot. Single-thread BLAS/OpenMP settings are enforced. RSS/output checks are sampled guards, not hard operating-system quotas.

## Independent tests

`evidence-v1/result.json` and `tests.txt` record **17 tests passed**. Coverage includes strict bundle key/dtype/inventory rejection; cap status and fixed ordering; ordinary exception classification; wrong returned case identity; preflight/cutoff handling; failed CPU measurement; timeout with no second arm; ambiguous kill and reap with no unbounded wait; and final budget exhaustion. Two actual tiny helper processes independently qualified `GetProcessTimes` after normal exit and after timeout/kill. They perform only a small integer sum or sleep, not solver work.

Measured review cost:

- Test active wall: 0.5000730000028852 seconds.
- Test parent CPU: 0.359375 seconds.
- Tiny helper child CPU: 0.03125 + 0.046875 = 0.078125 seconds.
- Total measured test CPU: 0.4375 seconds.

The parent was advised to reserve a conservative **1 second wall and 1 second CPU** for this test invocation, including outer startup. Any later test, preparation or auditor run must also enter the same aggregate 240-second receipt; the batch does not automatically discover those external costs. The two source-case wall durations are separately deducted from the old source-work ledger. No source solves occurred here.

The validation workflow guided the separation of scientific outcomes from harness failures and the explicit measurement/isolation claims. Source-case results and online-versus-true quality remain unobserved by this review.
