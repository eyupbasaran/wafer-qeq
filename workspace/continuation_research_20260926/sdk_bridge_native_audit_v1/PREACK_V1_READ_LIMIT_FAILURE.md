# Preserved local audit integration failure

The actual SDK runtime finished normally. Complete retrieval preserved 1,156
files under receipt `9c9a8269cdbacde8de222a846d22f5795fef862061939eab2061a0ae28920a45`.
This is not itself numerical or timing acceptance.

On 2026-09-26 at approximately 18:10 UTC, root invoked the unchanged
`audit_native.py single` against the actual runtime and admission
`d048a621b3fba06fdaf9c1d47bbfe10809e316c5ac81604755b87c958df6058e`.
It exited 1 at line183, `read(folder/'bootstrap.py')`, through the default
64 MiB bounded-read check at line42. The exact already-frozen bootstrap is
75,433,069 bytes, SHA-256
`c62cf44e9712036e7cd6c827f69163892dfe9e9ceeb31578162ec7680e052b41`.
The exception was `ValueError: Bounded evidence file`.

The failure precedes the numerical and clock audit. No preack-v1.json was
written. There was no new SSH, simulator operation or change to remote evidence.
The original auditor remains unchanged. A separately reviewed local v2 may
correct only the bootstrap/launch-source read-size integration mismatch. All
receipt, source, numerical, lifecycle, clock and actual-ACK gates must remain.
This correction does not turn an untested scientific result into a pass.
