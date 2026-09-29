# Independent local fixture and numerical gate review

**Decision: GO for this exact local fixture and prospective numerical rule.**
No fixture-level blocking defect was found. This is not a compiler, simulator,
protocol, timing, full-solver, or publication acceptance. Native execution still
requires its separately admitted wrapper, complete compiled initializer/resource
proof, custody, protocol, output, persistence, and terminal-evidence gates.

## Frozen review target

- `prepare.py`: `643451a78999b5cb008f99f23c30076bb1e660f5d1401761404a7e00c4cae56d`
- `fixture-v1/manifest.json`: `91aebf9ea9e1af965279525bbfef04e0351d4ba6ac6ee3cb2ecca3b075b001c5`
- Runtime input archive: `b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880`
- Local oracle archive: `54dcdd815ffb7537ba2c7fbfdc67a2c143f3928c27c4921534787e95f71cc61e`
- Independent test: `2f27b75734587f5573a83354e288afdacd1277bc084329eaac4ea881c5a6ef81`
- Bounded test capture result: `0ff41507aaac7aa6677d3346186f677c62b67a45a738123548c859f70363db48`

All six tests passed, without skips, in 3.306 test seconds. The one-process
bounded runner confirmed termination, exit zero, 3.609375 CPU seconds, and
3.6959414 wall seconds. It executed no SDK, compiler, runtime, SSH, or network.
Only this review directory was written. Existing fixture/source/evidence files
were read and preserved.

## What was checked

1. **Mapping and ownership.** Independent explicit scatter reconstructed original
   row order from every geometric PE/lane. Seed0 gather then reproduced every
   checkpoint q55/q48 word, and every input word at ownership
   `3*(40*y+x)+lane`. The seed0 permutation equals the fixed RNG construction;
   both permutation pairs are bijections and inverses. The oracle's effective
   original vectors equal the inverse-permuted effective SDK vectors.

2. **All-owner matrix proof.** A separate decoder visited all 1,000 packed PEs,
   enforced current 1,380/75/120 capacities, live spans, strictly ordered unique
   maps/slots, and zero padding. It converted packed seed0 coordinates directly
   back to original coordinates, rather than comparing against a permuted CSR.
   All 1,259,670 coordinates were unique and matched the original CSR; every
   coefficient word matched bit-for-bit.

3. **Exact reference independence.** The producer's helper and independent math
   cross-check were inspected. The review additionally converted exact FP32
   values through Python's exact `float.as_integer_ratio`, scaled operands to
   integers at 2^-149, and accumulated products at 2^-298. Neither producer
   bit-decoder nor its oracle generation was reused. All 6,000 exact signed
   sums and absolute-product sums matched. Every product was divisible by its
   declared dyadic quantum. Minimum product grid exponent was -99, above -126;
   every strict error-enlarged absolute sum was below maximum finite FP32.

4. **Acceptance mechanics.** Exact rational acceptance was independently checked
   for all 6,000 geometric Neumaier reference outputs in original row order.
   The rounded exact-reference self-check also passed. Finite large-error
   mutation failed; NaN, infinity, nonzero subnormal, wrong shape, and wrong
   word dtype were rejected. No rounded FP64 bound determines acceptance.

5. **Signed zero and oracle ownership.** Canonicalization maps both zero signs
   to +0 without changing other words or its input array. Exact numerical
   decoding treats the zero signs equally. The actual frozen inputs change
   zero words. Raw and effective words are retained only in the local oracle.
   The runtime input archive contains exactly `input_bits` and `run_config`,
   with no exact references. This proves archive separation, not a future
   runtime-package allowlist or device persistence claim.

## Gamma117 assumptions and remaining native requirements

The retained ordinary source has a per-product conservative depth of one
multiply, at most 75 local accumulated columns, one north/south sum, and at most
40 final block sums. Thus `117/(2^24-117)` is valid under normal FP32
round-to-nearest arithmetic, separate multiply/add or a no-larger-error FMA,
single consumption of each coefficient, and complete output accumulation.
The exact input-specific grid and overflow certificates support the normal
arithmetic model for any allowed association. They do not establish that new
compiled code executes that association, consumes terms once, or returns a
complete output. Those remain source/executable/protocol obligations.

The two ordinary epochs must each use these same frozen inputs and ordinary
kernel semantics. New row-to-column transpose and output-history logic must
preserve the all-owner word mapping. Returned outputs must be decoded from SDK
seed0 row ownership to original row order before applying this oracle.

The `audit_original` helper is a numerical function, not an authenticated
evidence loader. A future native auditor must bind the exact producer,
manifest, input archive, and local oracle hashes above before calling it.
It must reject malformed/missing captures and independently gate protocol and
custody. Never place `oracle-LOCAL-ONLY.npz` in the remote package. Tolerance
and references must remain unchanged after native results become visible.

## Fair comparison and small clarity point

This is a common-quality comparison of two different established implementations:
SDK seed0 2-D partitioning and ordinary association versus geometric row-owned
Neumaier arithmetic and communication. Same H32, q55/q48, PE count, accepted
quality bound, and matching cold-root timing are necessary. They do not isolate
communication or arithmetic as the cause of a performance difference. Retain
the row-owned arm's stricter bitwise Neumaier test. Report both quality levels
and the checked-versus-prevalidated fault policies explicitly. The historical
249,380-cycle READY-to-DONE one-H result is not a matched two-H comparison.

The producer's assertion label `Recover exact original q55/q48 checkpoint words`
could be read ambiguously: the checkpoint archive is already in the seed0
solver order. The mapping itself is correct, and this wording does not block
the fixture. In explanations, call it “recover the exact source checkpoint
words in seed0 order.” No preserved producer file was changed for this review.
