# Detached strict full-solver progress compile

Compile-only operation. The frozen candidate is2ede9d49…a7681; kernel e9cf7f2e…ae63f.
All1003 other sources and1000 CSR initializer modules remain unchanged. Root
simprint markers retain the strict P2/5e-7 algorithm. Instrumentation cost and fit
are unknown until this compile; no solver execution is requested.

The existing same-geometry compile took646.94seconds. This version retains its
1200second compiler,1380second supervisor and1440second bootstrap limits, two
workers,40x25 logical/47x27 fabric geometry,1000-image checks, exact CSR initializer
checks and48,128byte static-memory ceiling (1024byte reserve).

The old failed native operation remains FAIL_TRANSPORT/FAIL_RUNTIME, runtime−9 and
guard exit120. Its delivered diagnostic digest8b3cdacd…f01d and exact completed
closure c650be55…14762 are the predecessor. No old canonical receipt is invented.
Local admission replays delivered-file custody and the completed two-connection
Linux disconnect test0e7302fe…18e3. Remote admission checks the exact received
diagnostic guard entry, preserved failure records and absence of compiler work.

The reviewed detached adapter uses the renewed19:00UTC/22:00Istanbul cutoff.
One intake SSH returns only DETACHED/process-created. The bootstrap replaces all
stdio descriptors, then runs the unchanged compiler supervisor. Guard finish and
log sealing precede canonical receipt hashing. No SSH pipe carries progress while
the compiler runs.

`control.py progress` makes one read-only observation into a fresh progress-vN.
`control.py collect --wait-seconds 900` makes one read-only bounded receipt wait and
retrieval. It checks bootstrap termination, stable receipt and file hashes, then
uses the preserved complete receipt verifier. ACK remains a separate exact-digest
operation and cancels any shutdown countdown. No operation automatically retries,
cleans up files, invokes a simulator or powers off the VM.

Source generation: `python -B derive.py` (local only).
After all focused tests pass into tests-v1, prepare with
`python -B control.py prepare --prior-receipt 8b3cdacdfc8c74a00ead6818f9df39a768f4eb7295da60a1cf5a6298c0d4f01d`.
Then root reviews `control.py review`, launches once with`control.py launch`, and
later collects/acknowledges. The detached dispatch is not a compiled result.
