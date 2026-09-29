# Source-only review corrections

No real scientific payload, provenance binding, future authorization, SSH
intent, compiler invocation or SDK/native operation has been created by this
work. Temporary test inputs are explicitly synthetic and cannot pass the real
admission contract.

The original source and 15-test record are preserved byte-for-byte in
`source-checkpoint-v1/`. The exact consumed bootstrap is now hashed against the
verified preparation immediately before its single transport call.

The adapted process helper discovers simulator logs at `sim.log`,
`scientific/sim.log` and `scientific/build/sim.log`. Their aggregate cap remains
1 MiB. Unexpected locations, linked or irregular logs and linked directories
fail closed. A bounded follow-up scan reads newly created permitted logs rather
than accepting their inventory alone. Fatal records retain their relative
source path. The final scan runs after the child group is known terminated.
This avoids assuming the SDK's log placement after moving the build directory.

Current synthetic Windows results: 16 source/policy tests pass in 0.103 s;
14 log/fake-process tests pass in 0.063 s. The fake process tests execute no
child process and include late fatal records, late oversize logs, unexpected
paths and logs created between censuses. The inherited termination/census
functions remain AST-identical at this checkpoint. Linux/native execution is
unverified.

One issue remains open: the inherited termination helper catches
`BaseException`, so an ordinary raised alarm may not enforce the stated
45-second fallback termination bound. Auto-review rejected a proposed hard
bootstrap exit because it could leave process-group/guard custody unresolved.
That patch was not applied or bypassed. Root is choosing a safer correction.
The adapter is consequently not declared launch-ready at this checkpoint.

This is future-operation infrastructure only. It provides no new chemistry,
full-3000 solver result, speedup, publication evidence or authorization.
