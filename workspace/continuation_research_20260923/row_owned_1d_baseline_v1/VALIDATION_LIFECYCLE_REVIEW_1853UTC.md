# Validation placement before the next operator comparison

Source review only, 23 September 2026. No checks were removed, no existing
acceptance changed, and no timing improvement is claimed by this note.

The dense and sparse implementations must be compared under an explicitly
matched lifecycle. The current checked prototypes remain valid for their stated
contracts; they do not establish the best production implementation of either
communication mechanism.

## Matrix-static work

The corrected projected source checks CSR bounds, ordered columns and finite
coefficients at kernel.csl lines 102–114, invoked on every H at line 563. The
centered equivalents are lines 125–137 and 627. A setup-only version requires
authenticated immutable matrix bytes, capacity and index interpretation, with
no intervening host DMA or aliased device writes. A new timestep's CSR requires
fresh validation even when a union communication plan remains unchanged.

## Changing vectors and transport

Each active input must still be checked at its origin. Replacing a full-replica
finite scan (projected lines 170–175; centered lines 187–196) requires:

- all-owner input/error agreement before anyone consumes received values;
- exact-copy and signed-zero semantics for every path;
- complete current-epoch coverage, correct bounds, lanes and strides;
- safe receive/transmit/DSR retirement before buffer reuse;
- an explicit fault model for post-validation corruption.

Static metadata identity and a successful endpoint do not establish all these
properties. Epoch/mode/mask admission, dynamic input checks, arithmetic finite
checks and independent residual, charge-error and neutrality gates remain.

## Cost accounting

Matrix validation precedes READY and lies outside the per-H READY-to-DONE
interval, but inside the current resident solve. The replica finite scan is
inside both. Moving matrix validation before the startup clock would hide its
cost unless setup is charged separately or the common interval starts earlier.
Setup plus the declared number of changing-vector operations must be reported
for both arms. A different reuse count needs its own prospective workload;
do not subtract costs from the completed scalar/DSD comparison retrospectively.

## Source identities

- Projected: cho105_full_v1/abi6_rx_ut4_source_v1/candidate-v1/source/kernel.csl,
  SHA-256 f763744c51c773081c3e7a76bb50762a2ae332f944a56065c4c5a3d1281bddde.
- Centered: cho105_full_v1/centered_rx_ut4_source_v1/candidate-v1/source/kernel.csl,
  SHA-256 cc9f0876b391fd40148b2dbc47471463456a81f111e37393dd5e76b5197558b9.

The row-product source preview is a separate, uncompiled alternative. Its
competitiveness against natural CSL and SDK-style arithmetic still needs testing;
the explicit scalar helper is a correctness reference, not a proven optimal
baseline. See row_product_chunk_probe_v1/BASELINE_COMPETITIVENESS.md.
