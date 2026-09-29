# IR-v2 host-slice red team

Date: 2026-07-25

Status: the first host slice is useful structural scaffolding. It does not pass
K2, establish compiler-image binding, or authorize simulator launch.

## Validated foundation

The isolated `device_ir.py`, `device_codec.py`, and `device_verify.py` modules
provide immutable schemas, canonical codecs, deterministic hashes, v1-to-v2
structural replay, initial resource/memory accounting, and synthetic line,
branch, and congested fixtures. The focused v1/v2 suite passed 31 tests; the
complete repository passed 351 tests with three expected Windows symlink
skips. Synthetic fixtures explicitly make no compile or execution claim.

## Blocking findings

1. **Compiler provenance is self-declared.** A serialized image contract can
   label itself `compiler`, invent artifact digests, rebind its own hash, and
   currently receive `compiler_receipt_verified`, `image_binding_verified`,
   and `simulator_launch_eligible`. Static fields cannot establish compiler
   origin. A trusted artifact-root audit must read and hash real files, reject
   symlinks/omissions, parse compiler metadata, and return a separate
   non-serialized verification result. Until that exists, all three production
   booleans must remain false or the production path must fail closed.
2. **Routes are not PE-specific.** The current global direction/color/queue
   record cannot represent M4's coordinate-parity colors or its distinct
   boundary/interior RAMP and compass routes. Both permitted and actual route
   ledgers need PE/edge scope and exact local receive/transmit port templates.
3. **Imported resources are not representable.** Current task/DSR roles and
   the single-owner rule cannot ledger backend exchange resources together
   with all-reduce and SDK memcpy resources. Every resource needs an owner,
   kind, and schedule-allocatable flag; actual image ledgers must be complete,
   while schedule operations may use only allocatable backend resources.
4. **Rank-to-device mapping is unbound.** A logical `3 x 1` line can be
   rebound to a `1 x 3` profile. The profile needs an explicit logical-rank to
   compile-coordinate map, and verification must bind it to the v1 workload
   and compile parameters.
5. **Image, envelope, and storage are not mutually bound.** An image for the
   same profile can be paired with a different schedule. Compiler-symbol names
   are not checked against an actual address/size/type ledger. The image
   contract must bind descriptor layout, compile envelope, operation capacity,
   exports, and per-image symbol facts.
6. **Forwarding does not bind the deposited subrange.** Prior deposition tracks
   value, PE, storage ID, and epoch but not offset, count, or scalar type. The
   exact deposited range must be the later forwarding source.
7. **Arbitrary address-space labels bypass overlap checks.** Physical regions
   and alias classes must be profile-defined; schedules cannot invent regions.
8. **Descriptor and barrier checks are incomplete.** Descriptor count is not
   tied to record size/table layout/lifetime. Completion tokens are syntactic,
   not an aggregate stage-barrier or state-transition proof.
9. **Lifetime indexing uses observed slots.** It must use the bound abstract
   profile width or explicit `(epoch, slot)` endpoints.
10. **Canonical lists can duplicate semantic keys.** Digests, compile
    parameters, scalar types, PE receipts, resources, symbols, and operations
    need explicit key-uniqueness checks before dictionary conversion.

## Required hardening order

1. Disable self-authenticating compiler success; add regressions for invented
   artifacts and rebound compile parameters.
2. Bind logical mesh, rank/coordinate mapping, compile parameters, and
   profile/image dimensions.
3. Fix exact forwarded ranges, profile-owned address spaces, stable lifetime
   coordinates, and semantic-key uniqueness.
4. Replace global routes with exact per-PE/per-edge route templates and model
   imported nonallocatable resources.
5. Define a concrete descriptor record and symbol ledger, then bind the image
   envelope and storage layout.
6. Add explicit epoch/slot barrier records and a runtime status-transition
   contract.
7. Implement the trusted compiled-tree auditor. Only its opaque result may
   authorize the production static verifier.

## First remediation checkpoint

The same day, the following findings were converted into fail-closed code and
permanent regressions:

- serialized `compiler` receipts are rejected until a trusted artifact audit
  exists, so no current path reports compiler verification, image binding, or
  simulator eligibility;
- logical and device mesh shapes must match after all hashes are rebound;
- forwarded sources must match the exact previously deposited storage ID,
  word offset, word count, and scalar type;
- lifetime indexing uses the bound abstract profile's slots per epoch;
- physical address spaces and their alias classes are profile-owned, so an
  invented label or alias cannot evade overlap checks; and
- digests, parameters, scalar types, receipts, resources, allocations, slots,
  operations, and provenance lists enforce semantic-key uniqueness.

The focused v1/v2 suite now passes 38 tests and Ruff is clean. This closes
findings 1, 5, 6, 9, and 10 at the structural layer and closes the immediate
mesh-shape hole in finding 3. Explicit rank-to-compile coordinate binding,
PE-specific routes, imported-resource ownership, image/envelope/symbol
binding, concrete descriptor layout, aggregate barriers, and the trusted
artifact audit remain blocking work.

## K2 exit gate

K2 remains closed until the hardened model rejects every mutation above, a
trusted audit is derived from actual compiler artifacts, and the same generic
backend compiles and functionally runs the line, branch, and congested cases
through execution receipts with at least 30 percent compiler-reported memory
margin. Passing unit tests alone is not image binding or execution evidence.
