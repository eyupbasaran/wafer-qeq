# Compensated scalar arithmetic probe

## Verified result

The one-PE simulator probe compiled and completed successfully. Both planned
calls exactly matched the frozen binary32 reference for all eight cases,
including all per-term arithmetic states, final corrections, signed zeros,
padding and reset counters. There were 37 active terms per call.

This establishes the tested scalar arithmetic/reset behavior in this compiled
program. It does not establish distributed SpMV accuracy, complete-solver
convergence, speedup, general compiler behavior, or physical-hardware results.
The intermediate capture stores can affect compiler lowering; a distributed
candidate still needs its own native numerical screen.

## Preserved evidence

- `attempt-v1/result.json`: complete retrieval of 45 files; one compile and one
  SDK session, containing two planned identical calls, with no retry.
- Receipt: `0e32735a268a978c033f57b3b94f1e021f72eb329a93e0bdd289b5edfcd208b1`.
- `attempt-v1/retrieved/output/capture.npz`: SHA
  `0de380df92842dee785f5a9735e9bffc27a3c0429910201830fe9f7e2b10a852`.
- `numerical-audit-v1.json`: PASS_EXACT_CAPTURED_ARITHMETIC_WORDS_ONLY;
  4,736 captured words checked, zero mismatches. This count includes inputs,
  padding and status, not 4,736 independent scientific cases.
- `acknowledgement-v1/result.json`: receipt acknowledged; all guarded results
  received; no live compiler/container/simulator; shutdown countdown cancelled.

Independent raw replay also checked all four before/after snapshots, the exact
40-operation transfer/launch journal, and all 12 combined-capture array aliases.
Both prelaunch snapshots contain the exact inputs and poisoned outputs; both
postlaunch snapshots have the expected epochs, reset counters and padding.
The session has no recorded SDK or stop error. The aggregate capture is bitwise
equal to its two raw postlaunch snapshots, and the ACK binds the same receipt.

The input fixture was frozen before launch and contains no expected outputs.
Its manifest SHA is
`9a15a2ed7cf5d555fe2ae598366b84a50bc4564ca4edc064f37c5005467250cc`.
The independent oracle uses exact rational arithmetic and explicit nearest-even
binary32 rounding, crosschecked against NumPy FP32. Fourteen oracle tests,
fourteen audit tests, nineteen driver tests and twenty-three control tests passed.

Compile command wall time was 3.01 seconds; SDK session wall time was 21.88
seconds; total transport operation was 29.30 seconds. These are orchestration
durations, not device-performance measurements. Maximum inspected static memory
end was 35,952 bytes; this describes only this one-PE probe.

## Next implementation

Prepare the compensated 40x25 operator in a new local directory, preserving the
original source and all evidence. Use ordinary scalar arithmetic, with separate
north/south corrections and compensated owner accumulation. Do not borrow the
old ordered-Hq arithmetic DSRs during live trains: those overlap transport DSRs.

Before a native operator compile, check a host model that includes the actual
north/south grouping and both possible assignments of the local vector chunk.
Keep q48/q54/q55 and all original accuracy thresholds unchanged. Then verify
compiled memory and run the new native q55 product screen. A scalar-probe pass
alone does not admit full-solver integration.

VM i-05427334d0e0bf830 at 13.60.34.91 was left running. This operation has ended;
no further remote experiment has been launched by this task.
