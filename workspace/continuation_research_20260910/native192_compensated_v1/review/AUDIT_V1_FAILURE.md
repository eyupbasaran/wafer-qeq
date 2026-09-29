# Saved-audit v1 failure: generated ELF format

The first actual local audit ended with returncode2 in0.849616seconds under the
120second whole-child watchdog. Its preserved result is
actual-v1/result.json; the parent capture is actual-run-v1. The audited source
SHA remains a23ab8df5abaa3574e68f25d9ef5111ac8536af7b3a9f4b59a7d8d0380097b84.

The captured error was ValueError('No allocated low-address sections'). The
call to inspect_build visits the post-runtime generated/coord.elf before the
independent arithmetic replay. That generated file has no nonempty SHF_ALLOC
section, which the unchanged pre-runtime compute/auxiliary static parser
requires. The three added generated files carry program headers and payloads;
absence of allocated section-table entries must not be described as absence
of loaded bytes or memory use.

Read-only diagnosis found exactly these extra ELF files alongside the78 recorded
pre-runtime images:

| File | Bytes | SHA-256 |
|---|---:|---|
| generated/coord.elf | 1,984 | 4c438368c489700be9499d3ff92ed66a337cfba3b6a39402d8aa1d842bb68498 |
| generated/default.elf | 52,720 | 3ac83e67e4cc3af62b76d1080fc013d22f5549f7b227c95e86501f6ba5346bf3 |
| generated/MEMCPY_XY_ROUTES.elf | 824 | 433b0907e7d809212fcf5196a64cabbae9b80f95e9ac023c302a530b7c209d89 |

This is a saved-audit format mismatch. It supplies no arithmetic replay verdict
and is not an observed compute-SRAM overflow. The VM compile, session, raw
outputs, launch source and original audit remain preserved; no second remote
connection or device run follows from this failure.

The prospective correction is a separately named audit_saved_v2.py with a
tested helper: reparse all78 recorded files using the unchanged static parser
and require exact record equality; require exact closure with the three known
extras; separately inventory their headers and payload bounds, including low
and high PT_LOAD ranges. Make no additional SRAM-fit or placement claim for
those generated files. Retain every arithmetic and evidence-custody requirement.
