# Parallel checkpoint product: prospective numerical screen

This screen reuses the frozen 40-by-25 standalone ordinary-SpMV operator. It
does not qualify the 50-by-30 resident solver. Cases 48, 54 and 55 are exact
saved FP32 CPU-control checkpoint charges after charge projection. They are
not modified, projected again, or described as future native iterates. The
first proposed native screen uses case 55 in one fresh session.

## Independent calculation

The audit promotes the represented FP32 matrix H and captured FP32 charge q
to FP64. Original coordinates are recovered through the authenticated inverse
permutation. P(v) = v - sum(v)/3000, with `math.fsum` used for projection and
norm accumulation. Let D = ||P chi||, g = H64 q64, and y be the captured
ordinary native product promoted to FP64.

- True residual: eta_true = ||P(g + chi)|| / D.
- Host-FP64 proxy residual: eta_proxy = ||P(y + chi)|| / D.
- Projected product error: epsilon = ||P(y - g)|| / D.

The same P and D give |eta_proxy - eta_true| <= epsilon, up to the documented
FP64 reference arithmetic. This is an independent numerical screen, not an
exact-real bound or the earlier exact-dyadic gamma117 oracle. No device
projection, scalar division, reduction tree, norm or online decision is replayed.

Report unprojected product maximum absolute error and norm as well. Projection
removes a constant error component; a small epsilon cannot certify general
SpMV correctness.

## Fixed thresholds and interpretation

Keep the endpoint gates unchanged: eta_true <= 1e-6, maximum charge error
against the independently checked KKT reference <= 1e-6, and
|sum(q)|/||q||1 <= 2^-24. The online residual threshold remains 5e-7.
The report records its FP32 representation separately; host proxy decisions
use the stated real value 5e-7 and do not claim actual device acceptance.

Use epsilon <= 5e-7 as a prospective screening budget, derived from the gap
between the online and endpoint residual thresholds. It is a risk screen,
not a universal product-correctness threshold.

1. If the host proxy would pass its online gate while an independent endpoint
   gate fails, report an unsafe-acceptance risk in this host proxy.
2. If epsilon exceeds its budget, report indeterminate error-budget risk.
3. If the true residual passes 5e-7 but the proxy does not, report indeterminate
   false-rejection risk. In particular, case 55 cannot pass on epsilon alone.
4. If endpoint gates and the product budget pass, report a numerical screening
   pass. Whether the proxy accepts is a separate field. A true residual between
   5e-7 and 1e-6 crossing the online threshold is not itself a product failure.
5. Otherwise report the fixed input outside endpoint gates as indeterminate.

A passing case supports a subsequent solver-integration test. It establishes
neither a complete solve nor speedup, research novelty, native custody, or
actual device online acceptance. The transport/protocol audit remains separate.

## Inputs and output contract

`fixture-v1/native-inputs.npz` contains only q48, q54 and q55 as little-endian
uint32[3000] FP32 bits in permuted coordinates. `native-manifest.json` pins
this archive, every vector, CPU evidence, matrix, permutation and reference.
Its SHA256 is
`1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4`.
No reference products are packaged. Local `manifest.json` includes the exact
coefficient-coordinate check of all 1,259,670 coefficients in 1,000 packed
blocks, KKT check, independent baseline and optimistic final-rounding-only
illustration. That illustration is not a native prediction or a rigorous
lower bound on every native error component.

Native output NPZ has exactly `checkpoint_updates` int32[K] and
`hq_permuted` float32[K,3000]. K is 1 to 3; updates are unique members of
{48,54,55}, and their order labels output rows. Each operation uses a fresh
SDK session and one ordinary mode-0 call. The execution manifest binds the
fixture manifest SHA, output SHA, permuted coordinate order, selected input
bits, compiled receipt and successful protocol check. The audit never treats
these declarations alone as transport custody proof.
