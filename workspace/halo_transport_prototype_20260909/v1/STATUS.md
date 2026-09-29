# Paired sparse-halo transport: tiny simulator gate passed

2026-09-09. The first four-PE paired-FP32 transport prototype compiled and
completed in the installed SDK simulator. One top-level compilation and one
simulator session were used; neither timed out or retried. No physical hardware
was used. Old sources, data, reports and experiment namespaces were preserved.

## What ran

- Twelve matrix rows, three owned rows per PE, on a 2-by-2 compute rectangle.
- Two independent full-FP32 vector values per subscription, transported as u32
  bits alongside an epoch/destination-slot tag.
- Three epochs, ten nonempty directed peer batches per epoch, thirty messages
  total. There are 29 remote paired subscriptions per epoch: 87 deliveries and
  174 transported FP32 payload words across all three epochs.
- Required values are sent once to each receiving owner and reused locally by
  its matrix rows. The toy includes repeated uses and cross-corner traffic.
- The installed SDK message-passing library performs transport. The preserved
  Cerebras allreduce module handles one startup and twelve phase collectives.
  This prototype introduces no new allreduce or communication library.

## Observed results

The complete returned payload, send/receive traces, arrival bitmaps, exact status
counters, all error counters, and all thirteen small collective results passed
the host checks. The checks include unchanged signed-zero representations,
distinct finite FP32 values, reuse across epochs and poison padding. NaN and
subnormal transport mutation tests were host-only, not part of this simulator
run.

An independent local audit rebuilt halo values and packet histories from a
separately coded dense toy graph and owned input bits, without calling the
driver validator or using the saved packet trace as its oracle. All eight
returned arrays matched bitwise (1,448 32-bit words, including collective
representations), as did all 72 host-side SpMV scalar results. The package,
all ten packaged files and all returned-file hashes were independently checked.

All four compute-kernel ELFs passed static low-address section checks. Their
section endpoints range from 14,560 to 14,864 bytes; text ranges from 11,128 to
11,416 bytes. These are measurements of this diagnostic program, not a stack
bound or a water3000 solver memory result.

Fifty returned files were checked against the retrieval manifest, with that
manifest also preserved. Compiler and runtime exited zero. The runtime emitted
a duplicate bind-mount warning; it completed and all output checks passed.
Default simulator logs/traces were preserved; they were not analyzed as a
performance measurement. Orchestration wall times are not device cycle timings.

Evidence:

- `device-evidence-v1/operation.json`: compiler/runtime operation outcome.
- `device-evidence-v1/runtime-output/raw.npz`: all eight raw output arrays.
- `device-evidence-v1/runtime-output/result.json`: 32 checks, including 24 host
  CSR arithmetic comparisons using the returned bits.
- `device-evidence-v1/memory.json`: four ELF section inventories.
- `device-evidence-v1/retrieval_manifest.json`: returned file identities.
- `host/evidence-v1/result.json`: toy and saved-water host-only protocol audit.
- `host/driver-recheck-v2/result.json`: eleven runner test-double tests.
- `host/actual-recheck-v1/result.json`: independent audit of actual returned data.

Raw NPZ SHA-256:
`fd12e4b863f95267fb84d2ce45a1136f06548c9b5f8d4dfa5c77a8f4a2182fcf`.
Package SHA-256:
`7394f3de507cb2fcd5bc151808f66d6c3629b47ec8aeb79411978898cc7dc369`.

## Interpretation

This is a useful implementation milestone: the proposed paired full-precision
transport works through the actual SDK interface and coexists with the intended
small collective resources in this bounded example. Earlier host-only mapping
tests could not establish that.

It is not yet a research performance result. The four source owners execute in
serial phases, which would introduce an unsuitable number of global stages at
one thousand owners. No device SpMV or PCG ran here; the CSR arithmetic after
readback runs on the host. The three water3000 mappings were checked only as
saved host subscription lists, not simulated on one thousand PEs. There is no
new speedup, chemistry accuracy, large-scale liveness, or publishability claim.

## Next implementation gates

1. Add paired local CSR SpMV to the tiny device test. Separate owned and remote
   contributions and compare returned products with independent host references.
2. Replace the globally serialized source phases with a bounded, explicitly
   progress-safe sparse peer schedule. Test concurrent traffic and epoch reuse;
   do not assume this tiny schedule or its O(P) control arrays scale.
3. Compile the exact water3000 three-row-per-owner layout and remeasure actual
   complete-program memory. Qualify correctness before timing. Baseline and
   candidate must share matrix, ownership and numerical contract.

The current bounded operation has finished. No further remote job was launched.
The VM may be stopped if no other work needs it; it will be needed again for the
next compiler/simulator gate.
