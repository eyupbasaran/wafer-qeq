# Placement and summation order are separate choices

This saved-checkpoint diagnostic evaluates 80 FP32 products: four already fixed mappings, two term-order policies, two accumulation methods, and five preserved q vectors. It does not rerun or accept a solver, alter a tolerance, or execute the simulator.

Original per-row coefficient order gives identical product bits across all four placements. Compact addressing does not require sorting arithmetic terms by their new columns: all eight complete compact-CSR representations were independently rebuilt and checked against the original coefficient coordinates. A native validator accepting unsorted compact terms is still required.

Sorting terms after mapping changes naive FP32 association. Across the five fixed q vectors, maximum projected product error relative to norm(P chi) is 1.7570e-6 for the retained random order, 7.2399e-7 for original order, 7.8480e-7 for RCM, and 8.0724e-7 for geometric RCB. These are FP64-evaluated product-error diagnostics, not actual device stopping decisions or physical error limits. They do not establish that a corresponding solver fails.

Neumaier results match bit for bit across these eight mapping/order combinations at these five checkpoints, with maximum projected product error 1.9619e-7. This observed equality is not a theorem of order independence. All five retained random-sorted Neumaier Hq products are reproduced exactly. The final saved q has true projected relative residual 3.7031e-7; a cheap naive product can yield a much larger residual proxy for that same q.

Decision: future communication/mapping comparisons should keep mathematical coefficients and arithmetic term order explicit. Reordering traffic and unintentionally reordering floating-point sums would conflate two effects. This is a reproducibility control and a reason to retain compensated verification, not a new summation algorithm.

Independent saved audit checked all 80 serialized products and FP64 metrics, 10,077,360 coefficient terms across eight compact representations, five retained Hq joins, and 280 pairwise bit comparisons. It did not re-execute the FP32 producer.

- Producer result SHA: `bc0fecebd75467e74112e2c26c25b866a2ab842ed765d07cd7b6446f0a311688`.
- Independent audit `saved-audit-v1.json`: `16e222b139e8beb1b0e2b635efb167c3f9fa4adbfadb94571bab3214a1cabae7`.
- Original four-mapping structural audit: `454e3780b7108750b77b660314af292fcd62dc0e39bffe298f2cf7d045a19cf9`.

