# ABI4 resident diagnostic: local readiness

The source candidate is `../source_tools/candidate-v2`; its manifest SHA-256 is
`2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0`.
ABI3 and every earlier source/evidence version remain unchanged. No compiler,
SDK runtime, simulator, or scientific source case was executed during this work.

## Fixed operation

- One cold SDK session, one input H2D, one external `start`, at most three H calls.
- Logical purposes are initial Hp, checkpoint Hq, restarted Hp. All three use the
  compensated ordinary physical mode0 path on 40×25 PEs with three rows per owner.
- The original P2 diagnostic forces a checkpoint after update1. Reason5 means the
  checkpoint rejected and the third H completed. Reason1 means the checkpoint
  accepted, so the intended restart path was not exercised. Neither is a full
  solver qualification.
- Six pilot exports and22 native/readback exports give28 terminal reads. Floating
  native exports are preserved as raw u32 words and viewed as FP32 only locally.
  Each read retains both the widened wire and decoded owner rows.
- The ABI4 snapshot is9 words per PE: first Hp, q before checkpoint P2, and actual
  raw checkpoint Hq. It adds36 declared bytes per PE. Total declared pilot state
  is364 bytes, excluding pointers, DSDs, code, alignment and stack. Linked memory
  remains unknown until a new build is inspected against the48128-byte limit.

## Driver invocation after a separately qualified new compile

```text
cs_python -B probe_driver.py --build BUILD --input fixture/native-inputs.npz \
  --output FRESH_OUTPUT --candidate-manifest candidate-manifest.json \
  --expected-candidate-sha256 2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0 \
  --compile-receipt COMPILE_RECEIPT --expected-receipt-sha256 ACTUAL_COMPILE_RECEIPT_SHA
```

The enclosing controller must provide process bounds, exact ELF/matrix gates,
closed transport custody and acknowledgement. Driver readback success alone is
`PASS_TERMINAL_READBACK_ONLY`. It does not authenticate external process custody.
The compile receipt must contain successful returncode0 and exact
`candidate-manifest.json`, `source/*` and `build/*` identities.

The1426-byte input archive SHA-256 is
`f6d63373e7b241afbedd86d0280a36d39798b89ec034110c718308350891c398`.
It contains only immutable chi[3]/B[3] words in permuted ownership order,
`owner=40*y+x`, global index`3*owner+lane`; no matrix or expected output is uploaded.

## Independent local audits

`audit.load_problem()` authenticates the original frame997 permuted H32, chi and B.
`audit.audit(capture, h, chi, B)` checks the completed reason5 path. It replays
actual raw Hq plus chi, both captured gradient projection means, constrained
Jacobi and both restarted-search projection means. The collective model uses
explicit three-lane FP32 left folds, then the authenticated SDK association:
each row starts with x39 and adds x0…38; the final column starts with y24 and adds
y0…23. It uses exact integer binary32 addition rounding.

The native terminal audit checks all aliases, transpose inputs, untouched
q-column poison, epoch counters and receipts, and initializer local-nnz values.
Only the terminal epoch is externally read back; earlier epochs are checked by
the frozen resident callback assertions and retained pilot counters.

Replay is conditional on captured native Hq and division words. Division and
sqrt equation errors are descriptive. Independent promoted H32/input FP64
products report raw and projected errors for checkpoint Hq and restarted Hp;
they do not impose a new accuracy threshold. Initial-update and checkpoint-q
projection bitwise replay are unavailable because their earlier division state
is not retained. First Hp lacks a retained input vector, so no independent
product-accuracy claim is made for that snapshot.

Raw NPZ/wire identities, exact session operation ordering, retrieved receipt
identity and acknowledgement must also pass before native evidence is claimed.
The previous five-symbol/1500-owner outer audit cannot be reused unchanged.

## Retained bounded local checks

- `source_tools/snapshot-tests-v1`:8 source-only tests passed.
- `driver-tests-v1`:10 fake-SDK/source tests passed,4.61 seconds.
- `audit-tests-v1`:11 independent synthetic audit tests passed.
- `preparation-v1` is a preserved failure from a transcribed parent-driver hash;
  it failed before producing derived outputs. Corrected preparation is retained
  as `preparation-v2` and passed. No native attempt was involved.

Hashes of derived dependencies are in `helpers.json`; it is a local preparation
record, not an externally authenticated runtime receipt. No performance claim
is made from this instrumented diagnostic.
