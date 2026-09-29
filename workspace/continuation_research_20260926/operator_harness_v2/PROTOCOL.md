# Prospective v2 readback protocol

This version changes host-side instrumentation before any experiment using this harness. All v1 sources, tests, and fixture artifacts are preserved.

The full 3,000-row operator remains unchanged. Both arms still process q55 and q48 in one resident entry, using the same coefficient bits, geometric row order, explicit FP32 Neumaier arithmetic, device validation, lifecycle checks, and root timing bracket. Every one of the 6,000 numerical outputs is checked against the independent local oracle. There is no change to the timed kernel or its arithmetic.

## Why change the host reads?

The prior full-mesh runtime observations reviewed by the independent reviewer showed roughly 23–24 seconds for a 16-element-per-PE read and roughly 1,189 seconds for one H launch through its first readback. A linear extrapolation of four full 1,327-element CSR reads would consume roughly 7,700 seconds before accounting for H execution. This made the v1 instrumentation unsuitable for the current research window. These are planning estimates from a different run, not measured bounds for this candidate.

The prospective v2 read budgets are:

| Arm | D2H calls | Total elements read per PE | Widened raw-wire bytes, all PEs | Linear read-time estimate |
| --- | ---: | ---: | ---: | ---: |
| Dense | 22 | 232 | 928,000 | 334–348 s |
| Sparse | 36 | 512 | 2,048,000 | 736–768 s |

Adding two times the prior H wait gives rough totals of 2,712–2,726 seconds for dense and 3,114–3,146 seconds for sparse before fixed SDK overhead. A 3,600-second runtime cap is plausible for planning; it is not a proven upper bound. Any changed cap must be selected prospectively by the outer controller.

All these D2H operations are outside the device timing bracket. Reducing them does not create a measured device-cycle gain.

## Exact static observations

Before and after execution, every PE returns:

- The first 16 CSR coefficients and first 16 CSR columns.
- All four CSR row pointers and the owner tag.
- For sparse, the first 16 words of each descriptor, descriptor-offset, local-mask, and farther-mask array.
- For sparse, the complete 26-entry rank array, 24 incoming counts, and 26 outgoing counts.

The dynamic readback remains complete: all input echoes, all 6,000 outputs, all 40,000 status words, all lifecycle words, every PE's ten timestamps, the root common bracket, and final collective words.

## Evidence and fault-model limits

The initial static gate remains exhaustive. Before runtime, the separate compiled admission must authenticate every initialized CSR and metadata byte in all 1,000 compute ELFs, verify the owner-tag bijection, and verify actual low-memory/PT_LOAD headroom. The driver uploads only input vectors and the run configuration. It never uploads a CSR array, metadata array, or expected output.

The reviewed kernel has no authored CSR or metadata assignment after initialization. Its checked transport copy destinations are the dedicated row, packet, and compact-vector buffers; their live bounds and transfer retirement are checked by the unchanged device code. This is the intended immutable-static-state software contract. Source inspection and exhaustive ELF initialization do not prove that unobserved runtime memory corruption cannot occur.

V2 therefore explicitly reports:

```text
full_runtime_CSR_persistence_verified = false
full_runtime_metadata_persistence_verified = false
unread_static_tail_bytes_observed = false
```

Only the fixed readback prefixes and specified complete small arrays have direct before-and-after persistence evidence. An arbitrary runtime fault in an unread tail is not comprehensively covered by those observations. Full output and lifecycle acceptance remain mandatory, but cannot establish every untouched byte's persistence.

## Source and fixture bindings

The fixture remains `../operator_harness_v1/fixture-v1` with manifest SHA-256 `c42a4aabb141ab81247bdc568d766f5694e326624c22f73de4c6623a91dddd14`. The v1 compile-admission assembler remains authoritative because the compiled kernels and exhaustive static initializer gate are unchanged.

Current kernel SHA-256 values are dense `5d33ed01a1cf13ad113d26567d09b1e85ddd65e03ce82e77e5c4ad3547a95788` and sparse `22e02f19ee638a8001b11f96b6a83259f7d10f4ed6994bcbe04916d89981474d`. The external controller must bind the actual compiled candidate to the actual admission; this note does not replace that check.

`FREEZE.json` binds the two portable v2 files. The remote package may contain those files and the three existing input/initialization fixture files. Oracle bytes and local auditors remain local.

Nine synthetic SDK-boundary tests passed, including complete dense/sparse raw decoding, no launch retry, corrupted sampled metadata, corrupted final numerical output, invalid non-root clocks, exact prospective read budgets, and an explicit test showing that an unobserved CSR tail cannot support a full-persistence claim. No native result is claimed by those tests.
