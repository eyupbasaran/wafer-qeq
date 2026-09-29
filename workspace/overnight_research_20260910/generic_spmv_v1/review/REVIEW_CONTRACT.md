# Independent generic SpMV qualification review

10 September 2026. This file records the checks and their prelaunch assessment
for the first generic backend case. No remote operations by this reviewer.
Preserve the source qualification, earlier tiny kernels and reports.

## Source and mathematical target

The source is the qualified canonical FP64 water3000 CSR at
`water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz`,
SHA-256 `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`.
The hash matches the output recorded by the original source validation.

Freeze I=[0,1,...,191] before device results. Extract H[I,I] without adjusting
diagonals, introducing interactions, thresholding or dropping stored entries.
Canonical CSR entry order must remain explicit. Round each FP64 coefficient
once to FP32 for the device; the FP32 SpMV reference uses those rounded values.
Do not describe the device values as bit-identical to the FP64 source.

The mathematical target is the induced-matrix product H[I,I]x[I]. It is not
(Hx)[I] for the full source operator, an independently exported 192-atom QEq
system, or a physical fragment calculation. No SPD check is needed for SpMV.

The fixed diagnostic vectors use source-row index g=0..191:

- s[g]=1+g/256.
- t[g]=(-1)^g * (2+((37*g) mod257)/128).

These values are exactly representable in binary32. They are numerical test
vectors, not chemistry RHSs or source-engine charges. Each PE owns three
consecutive selected rows, owner=x+8*y on the 8-by-8 rectangle. One epoch only.

## Receive intervals and packed metadata

Independent reconstruction must derive halo columns from all active CSR column
indices, excluding owned columns, then sort in ownership-permuted index space.
For identity ownership that is the selected source-row order. Three rows per
owner imply each source contributes a contiguous one-to-three-element halo
interval. Noncontiguous source-local rows remain ordered but need not be all
0,1,2; sender entries must refer to exactly those required rows.

Check every packed-u16 lane: low half first, high half second; odd final lanes
use65535. Logical lengths and padded capacities are different. Terminal receive
prefix h is active metadata, not padding. No active slot may equal65535.

Before interval lookup, validate first-tag epoch and combined slot in[3,3+h).
Convert to halo offset and locate the unique half-open interval[start,end).
Prefix arrays must start at0, end ath and have strictly increasing steps1..3.
Require first tag to equal that interval's first combined slot. Then require
every expected tag to be the exact consecutive slot for the interval, with the
same epoch. A first tag in the middle of a valid interval is not a valid packet.

Require source owner in[0,P), source!=self and the correct bit-cut phase. Check
peer and halo bitmaps before committing a whole valid packet. Invalid data must
still advance physical receive completion count and preserve future receives.
Array accesses and index arithmetic must widen before multiplication/addition.
Binary search must never dereference owner[i] at the terminal prefix index i.

Validate send/receive reciprocity independently, including group length1..3,
ascending source-local rows, exact destination interval slots, phase-prefix
order and physical message counts. Each PE is exclusively source, sink or idle
in a phase. Compact bookkeeping does not establish unrestricted fabric progress.

## Memory and numerical acceptance

The actual common binary allocates every global maximum capacity on every PE.
Sum declared arrays at those capacities, including all packed padding, prefix
terminals, peer/halo bitmaps, diagnostic outputs, counters, buffers and scratch.
Do not substitute the maximum of per-owner active totals. ELF static sections,
code, imported state, layout gaps and stack/spills remain separate qualification
items; a logical-array sum is neither total resident memory nor a stack bound.

Reconstruct all four paired outputs in source CSR entry order with a separate
rounding at every binary32 multiplication and addition. Compare returned bits
against an independent rational rounding implementation and check all FP64
absolute bounds from exact FP32 products. Both split and original-order outputs
must use their own references. No tolerance relaxation after device results.

Data source, matrix shape, PE count, packet sizes and active bit levels must be
reported from this fixture. No complete solver, convergence, physical trajectory,
speedup, scalability or publishability conclusion follows from this gate alone.

## Prelaunch result

Independent source/fixture reconstruction and 11 local driver tests passed;
see `review/local-evidence-v1/result.json`. Fixture SHA-256 is
`f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766`;
driver SHA-256 is
`6b1edee1fa7159962e85ae32f88495f86ac81528294456f4a51ccffd8b4f1ca8`.

The independent reconstruction reads the full source CSR, selects the fixed192
rows, verifies every coefficient's FP64-to-FP32 rounding with an exact-rational
rounder, builds all source/destination subscriptions independently, and compares
every H2D array including packed lanes and padding. It does not import the new
fixture generator. All1,536 scalar FP32 references and their FP64 bounds agree.

The192-row principal slice contains7,180 entries, including192 diagonal entries.
It has2,887 imported scalar subscriptions and1,228 peer batches. Batch lengths
are one entry280 times, two entries237 times and three entries711 times. All12
bit-cut phases are active. Common capacities are K180, H102, outgoing peers40,
outgoing entries75 and incoming peers40.

Per PE, H2D arrays occupy1,952 bytes and distinct D2H arrays1,252 bytes. TX/RX,
the collective buffer and arithmetic scratch add108 bytes, yielding3,312 bytes
across all declared32-bit application arrays. This correctly includes common
capacity padding; it is not total resident usage. Pointer variables, scalar
controller state, descriptors, imported state, code, alignment and stack are
not certified by this sum. The13 output arrays contain20,032 words globally.

The driver tests reject all13 individual-output bit corruptions, wrong symbols,
dtype/shape errors, NaN/Inf, wrong summation order, invalid unsigned inputs and
no-op readbacks. They verify FP64 rejection against actual corrupted outputs
even when expected FP32 bits are changed to match. Independent rectangular
wire loops and injected load/H2D/launch/D2H/late-readback/stop failures pass.

Source review found no concrete prelaunch blocker. The receive routine validates
a complete consecutive interval and poison tail before committing payload or
bitmaps, with physical-count progress independent of acceptance. Binary search
guards the terminal group index. Odd-lane and previous-element checks are nested
to avoid relying on short-circuit protection for index safety. Frozen PE source
SHA-256 is `fe6d77d21cf323e40aeb0c7df0c8c0bbffa02cf0cf91dc47cf57d86e3d9682a2`.
This remains a source/host verdict; compiler, runtime and actual-output gates
are separate.
