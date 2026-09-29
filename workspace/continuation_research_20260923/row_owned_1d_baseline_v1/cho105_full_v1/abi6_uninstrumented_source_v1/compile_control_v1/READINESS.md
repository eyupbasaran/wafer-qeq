# Deferred uninstrumented ABI6 compiler

This adapter uses the actual qualified ABI6 compiler sources, complete candidate
and acknowledged compile ancestry. One compiler, 600 seconds, two workers,
35 exact CSR images, all-image 48,128-byte reserve gate. No simulator, cleanup,
shutdown or retry. The existing global no-live-work guard still serializes it.

The only candidate kernel change removes QFP progress output. A fresh native
terminal/endpoint/counter/full-CSR audit is required later. Historical progress
records and the earlier accepted audit must not be relabelled as this result.
The new runtime must not require QFP events that this source intentionally lacks.

Tests must run actual same-depth package preparation and remote source identity
checks, followed by lifecycle.launch with a subprocess stub capturing the real
bootstrap. Such staging is explicitly marked local-only and is preserved. No
SSH or compiler runs in the tests. Only after review may derive.py generate
operational sources; actual preparation and remote dispatch remain separate.
