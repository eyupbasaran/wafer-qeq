# Saved-protocol serialization correction

The first custody audit stopped at `prepared protocol exact LF serialization`.
Its source and failure evidence are retained unchanged.

Read-only inspection found that the local prepared protocol and remote protocol
are byte-identical (SHA-256
`2a636a7d2a7d960f37931bbae99f133c729878753e05629a94d6e84438cb4fb4`).
Both contain LF line endings and exactly match serialization of the protocol
object in the sealed payload. Neither contains CRLF.

The launcher constructs nested `input_identities` in sorted filename order.
The independent expected object used the input manifest's original insertion
order. These objects are semantically equal; serializing the independently
assembled object changed key order and caused the v1 rejection.

Version 2 retains the complete independent semantic-protocol check. After that
check, both exact-byte comparisons use LF serialization of the authenticated
payload protocol. No input, process, resource, manifest, raw-file, warning,
zero-step, dump-identity, or numerical-scope gate is relaxed.

Synthetic tests reproduce the producer's sorted nested order, demonstrate the
v1 rejection and v2 acceptance, and retain rejection of CRLF or a protocol byte
order changed outside the sealed payload. This is an auditor correction; no
source process, SSH operation, or actual custody rerun was performed here.
