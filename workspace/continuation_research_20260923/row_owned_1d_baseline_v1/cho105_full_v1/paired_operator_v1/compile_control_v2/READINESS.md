# Paired component compiler v2

This additive derivative preserves v1 and the exact ABI7 candidate. It corrects the inherited package permutation to the candidate's 105-entry identity permutation, SHA-256 `ee05dea138625e0b8dca2a6e0fe61e964e3b175e7bf029da0d0266f1cb694a98`.

The actual generated `package_paths()` is exercised against all local candidate inputs, not just inspected as text. All four carried inputs are authenticated. As in the qualified CHO ABI6 compiler, H32 and matrix-array NPZ files are local source-audit evidence, not transmitted compiler inputs; the package contains their generated CSR source modules, initializer manifest, candidate manifest and identity permutation. Every compiled CSR initializer is still checked independently.

The unchanged limits are one compiler, 1200 seconds, two workers, 35 compute images, and low-memory end at most 48128 bytes. No compiler or simulator is invoked by these tests. Actual source generation and preparation still require the closed scalar-profile receipt and exact acknowledgement. V1's erroneous package is never prepared or launched.
