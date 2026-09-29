# Full3000 existing-operator numerical qualification

12 September 2026, continuation after the user requested more experiments.
Keep the VM running. Its observed AWS Stop behavior has been attested, but the
guard is disarmed and no shutdown has been requested.

Reuse the exact compile-v3 build, without CSL edits or compilation, in a fresh
runtime-v1 namespace. One SSH process and one simulator session, with a
1,200-second simulator bound, exercise the previously specified four calls:
ordinary(chi), Kahan(probe), Kahan(chi), ordinary(probe). Source vectors enter
only through row ownership; the native-column redistribution remains on device.
All required snapshots and matrix-persistence evidence are returned. This
operation contains no full solver, physical-device execution or automatic retry.

The local-only numerical oracle now passes. Eleven small numerical tests pass;
an independent source review found no blocking defect. All 1,259,670 live native
coefficients were decoded and compared bitwise with the frozen CSR. A separately
implemented fixed-integer accumulator checked all 6,000 exact dot/absolute-sum
pairs. Input/product grid minima are -75/-92, above the prospective -126 floor;
the strict overflow bound passes. The original gamma117 and canonical Kahan
acceptance rules are unchanged. Reference outputs are excluded from the VM.

Oracle manifest SHA-256:
`6d00cff4c20eb3e34ec98b2761109c84d32b2d921eb279fcc9c567334fb652f3`.
Oracle archive SHA-256:
`7131aba740460e70c63d2ee9c0ed278225a2b63ae2cc5c884f585c929bd3b604`.
Original compiled receipt:
`158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf`.

The complete local audit must independently replay protocol checks, numerical
checks, every original compiled image, generated auxiliary inventory, exact
source/input persistence and process termination. A failed native numerical
gate remains failed. No timing interpretation precedes full qualification.
Any reported cycles describe the instrumented READY-release to DONE-gather
wrapper region, not a full solver or isolated SpMV kernel.

## Subsequent memory decision

Read-only ELF/source review found 5,636 bytes in selected named wrapper
functions, including essential synchronization. Diagnostic arrays total only
376 bytes and some are active control. Removing them alone cannot resolve the
planned full-solver history shortfall. Ordinary work buffers total 3,360 bytes;
the Kahan packet and gathered input column total 1,264 bytes. Their different
mode lifetimes make cross-mode storage sharing a candidate. The gathered input
column is essential data, not an expendable observation. No saving is measured
until a separate version compiles and passes mixed-mode validation.
