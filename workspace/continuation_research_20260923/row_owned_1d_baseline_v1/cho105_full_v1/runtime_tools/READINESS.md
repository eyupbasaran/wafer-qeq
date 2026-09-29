# CHO105 native runtime readiness

Both source adapters are local-only and bind the frozen complete frame0,
identity order, 7-by-5 mapping with three rows per owner. Each requests exactly
one cold solve, one 840-byte chi/B upload and 27 readbacks (33,880 wire bytes).
The full 105 outputs and the same terminal scalar/vector/counter states are
retained. No reference charges or trajectory are included in the package.

The parent selected fixed SDK/supervisor/outer bounds of 1200/1380/1440 seconds
per arm, with the existing 180-second publication margin and absolute
19:00 UTC deadline. A cap or error is retained as nonacceptance; it is not
silently retried. The detached transport and read-only collector are reused.

No operational runtime controls exist yet. An actual successful corresponding
compile receipt and exact ACK are required before preparation. Admission
replays the closed complete compiler receipt and detached launch intent;
preparation also replays all 35 compute ELFs and every CSR initializer word.

Commands, executed separately for ABI5 and ABI6 after review:

```
python -B abi5/prepare_fixture.py --output abi5/fixture-v1
python -B abi5/prepare_outer.py --compile-receipt-sha256 ACTUAL_SHA --runtime-seconds 1200 --fixture-manifest-sha256 ACTUAL_INPUT_SHA
```

Use the corresponding absolute paths from the workspace rather than assuming
the working directory. The generated control is in
`cho105_full_v1/runtime_control_abi5_v1` (or ABI6 equivalent). Root alone runs
its review, launch, read-only collection, ACK, and finalization. The finalizer
is `abi5/finalize_outer.py`, writing a fresh `abi5-native-final-audit-v1`.

The source manifest inherited a stale diagnostic-only progress-root field
`[39,24]`. The actual frozen CSL root is `[6,4]`. This is recorded explicitly
in the final result and must be used by any CHO progress parser. Neither the
matrix layout nor the arithmetic depends on the stale metadata.

ABI5 retains the original P2 method; ABI6 uses the known constrained-residual
update, with its separate source-derived counter ledger. The auditors retain
the exact respective endpoint/terminal functions. Captured divisions and
square roots are not independently reconstructed, and the whole trajectory
is not bit-replayed. Independent FP64 endpoint checks remain mandatory.

Synthetic tests are 25 per arm plus six two-arm outer tests. Initial test
failures are preserved: reference field names and an odd-size toy expectation
were corrected before qualification. No numerical tolerance was changed.
