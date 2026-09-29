# Reproducing the compact compile evidence audit

This directory preserves the single E3e compiler attempt and its negative
result. Read RESULT.md and terminal-audit-v1/result.json first. The complete
namespace is frozen by SHA256_MANIFEST.json; the manifest itself and the separate
Git publication-operation directory are excluded from its file map.

The compiler input is the exact candidate-v1 from the preceding compact-control
design. The terminal receipt, package, preparation, source test capture, launch,
progress, retrieval, acknowledgement, VM observations, and verbose compiler logs
are retained. The only compiler-command change from E3c is --verbose. Terminal
temporary files were eligible for receipt inclusion; no retained object or map
was produced. No SDK executable binaries are newly published by this dossier.

For a read-only local test, run Python 3 with `-B test_adapter.py` from this
directory. The nine tests parse and validate the preserved package; none launches
a process on the VM. The source design has its separate 18-test record. These
are same-author tests, not new external independent validation.

The audit_failure.py program created terminal-audit-v1 with exclusive writes.
To reproduce the audit, use a separate copy and a fresh output directory; do
not overwrite the frozen result. It validates receipt closure and hashes,
source equality, terminal/ACK states and all frozen E3b, E3c and E3d files.
Its recorded output is complete without rerunning a compiler or simulator.

Never run compile_once.py launch, collect or ack to reproduce this result.
Those one-shot operations are consumed, and their admission dates are historical.
Local verification of old receipts is not authorization for a new VM operation.
All older numerical acceptance and timing limitations remain unchanged.
