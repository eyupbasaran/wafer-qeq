# Prospective ABI4 runtime boundary

Preparation is local only and requires the actual successful resident ABI4
compile receipt plus its exact completed ACK. A guessed or predecessor receipt
cannot satisfy the source/build gate. The source manifest is
`2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0`.

The adapter reuses the tested guarded runtime transport. It creates one fresh
runtime namespace and permits one SDK session, one immutable chi/B upload, one
external start and at most three internal compensated ordinary H applications.
There are no host transfers between those H applications, no compiler call,
no retries, no cleanup and no VM shutdown.

Fixed bounds in seconds: runtime5400, runner5580, outer5640, transport5880,
overall6300. No cap extension is implemented. Read-only ELF and coefficient
checks precede the runtime. All packaged sources remain unchanged and the same
original ELFs and coefficients are checked after the runtime.

Runtime success means terminal readback only. It must be followed by exact
retrieved receipt verification, raw-wire/session verification, independent
checkpoint/restart replay, and exact ACK. Reason1 is restart-not-exercised;
reason5 is the intended completed third-H path. Neither is a full solver result.

`capture_session.check_session(output, expected_capture_identity)` returns a
raw-session proof and decoded arrays. The caller must bind expected identity and
every retrieved file to the actual runtime receipt before using that proof.
`audit.load_problem()` loads pinned frame997 inputs; `audit.audit(capture,h,chi,B)`
checks the reason5 path. Initial-update/q-projection bitwise replay, division and
sqrt accuracy certification, full-solver qualification and timing claims remain
explicitly unavailable.

Local preparation command after compilation and acknowledgement:

```text
python -B prepare_runtime.py --compile-receipt-sha256 ACTUAL_RECEIPT_SHA
```

This command creates `../runtime_control_v1` only. It does not connect or launch.
The parent agent retains ownership of subsequent review, launch, retrieval and
acknowledgement.
