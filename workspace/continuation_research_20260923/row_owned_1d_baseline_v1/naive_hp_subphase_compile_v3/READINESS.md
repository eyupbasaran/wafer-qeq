# Final deferred profile compiler

The sole predecessor is the actual completed CHO ABI6-v3 runtime and exact ACK.
No receipt is assumed. This source imports the pinned compile-v1 implementation
and changes only its output namespace/job/schema and predecessor binding.
The actual receipt must be supplied to `derive.py --prior-receipt SHA` only
after closure. No controls, preparation, compiler or network have been run.

The1200-second compiler limit, two workers,1000 CSR initializer checks and
48128-byte low-memory ceiling remain unchanged. Preserve v1/v2 and failures.
