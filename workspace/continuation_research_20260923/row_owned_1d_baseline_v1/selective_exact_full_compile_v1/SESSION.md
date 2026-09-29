# Selective/exact full solver compile

One bounded compile-only operation was launched at approximately 04:05 UTC on 23 September 2026. The active terminal session is **77654**. Resume that session; do not launch a second remote operation while it is unresolved.

The frozen candidate is `72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34`. It combines exact gather with forward-naive Krylov products and Neumaier checkpoint products. The original full P2 recurrence, strict online stopping rule and independent final accuracy requirements remain unchanged. This is a separate engineering candidate, not evidence that compensation beats pairwise summation.

Prerequisite exact-gather runtime receipt `89403aecb10791d1b0d8e588d8a66d1a7e0ed2181ddd3c15bb23ac97361b6549` was fully retrieved and acknowledged with shutdown cancelled. Final audit `74e46fd10f4ace5b29191c555aed61be9fc086122d2df736470b626e69428f19` passed the numerical checks and all-3,000-word equality criterion. The matched operator comparison measured 661,728 versus 502,320 cycles; full-solver speedup remains unproven.

The compile uses one SSH operation, one compiler invocation, two compiler workers, a 1,200-second compiler limit and complete CSR/ELF checks with a 1,024-byte static-memory reserve. No simulator session, retry, cleanup or shutdown is requested. Local source freeze, control derivation, preparation and review captures passed.

Namespace: `/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-compile-v1`.

After retrieval, review and acknowledge the actual receipt using `control.py ack-review` and `control.py ack`. Preserve any failure. The VM must remain on.
