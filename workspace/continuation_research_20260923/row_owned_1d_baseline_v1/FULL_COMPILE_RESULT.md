# Full resident P2 solver: compile result

The frozen ABI5 resident solver compiles and passes the stored-image SRAM and complete CSR-initializer checks. This establishes static fit for this build. It does not establish simulator execution, solver convergence, numerical acceptance, runtime placement, dynamic-stack safety, or performance.

## Compute-PE footprint

Both builds contain 1,000 compute images and 14 I/O/helper images. The comparison below uses the compute images, associated with authored owners by their exact three-array CSR payloads. All 1,000 owners retain identical CSR values, columns and row pointers. The 14 non-compute images have unchanged memory-end distributions.

| Stored-image measurement, bytes | Standalone 1D operator | Full resident P2 solver |
| --- | ---: | ---: |
| Compute-image minimum low-memory end | 31,472 | 42,560 |
| Compute-image maximum low-memory end | 31,744 | 43,008 |
| Maximum across all images | 35,952 | 43,008 |
| Headroom above worst compute image to 49,152-byte SRAM limit | 17,408 | 6,144 |
| Headroom above worst compute image after preserving the 1,024-byte reserve | 16,384 | 5,120 |

Owner 999 is the largest compute image in both builds. Its footprint increases by 11,264 bytes. Paired increases are 11,088 bytes for 938 owners, 11,072 bytes for 61 owners, and 11,264 bytes for owner 999. Comparing only the two global maxima would understate this compute-PE cost because the standalone maximum belongs to an I/O/helper image.

Most of the added space is code: `.text` grows by 10,656–10,832 bytes per compute image. `.data.lo` grows by 24 bytes, `.data` by 22 bytes, and `.bss` by 372 bytes on 999 owners or 380 bytes on owner 999. The 1,024-byte task-table section is unchanged. Alignment accounts for the remaining difference between section-size sums and memory ends.

## Verification and provenance

The local review authenticated the receipt-bound memory, initializer, source-manifest and compiler records, then reran the retained read-only ELF and CSR inspectors on both preserved builds. Both complete replays matched their recorded JSON exactly. The initializer proof covers 2,624,000 logical elements / 7,876,000 matrix bytes across all 1,000 compute images; every owner payload also matched between builds. Physical destination decoding remains explicitly unverified.

- Full source: `full_source_v1/candidate-v1/manifest.json`, SHA-256 `e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca`.
- Full compile evidence: `full_compile_v2/attempt-v1/retrieved/`; receipt `813eb3a2d9cad1fe34318cdfa8400a4a9178fe4e065b8c64a33818244915c4cb`, exact acknowledgement in `full_compile_v2/acknowledgement-v1/result.json`.
- Full `memory.json`: SHA-256 `7eb896e010056f99d43fd6f2b761162995b78b99409ddfdb5157e59f8915fa0b`; `initialized-memory.json`: `b2d82a53ed358cc6edb23c357d315b857eb52cde3e74b9d6277b5c84322f004d`.
- Baseline evidence: `compile_control_v2/attempt-v1/retrieved/`; receipt `9299a5ad7230ff95c1f87522754f053126683a254948fc255a9509eaf5c66d55`.
- Baseline `memory.json`: SHA-256 `81bf9cbdb6d3cf9e62486d3d72204597df316bd7632e4ee1aca0f7b4aa2bbea5`; `initialized-memory.json`: `5c9ff79963603a8f2121feb95eb793670bfa10b2710313848111901bcd1a2c57`.

The acknowledged operation invoked the compiler once and requested zero runtime sessions or scientific entrypoints. Compiler wall time was 581.241 seconds; the complete operation/retrieval took 630.546 seconds. These are orchestration durations, not device-performance measurements. The VM was kept on.

This result applies to the baseline full-P2 solver using the existing gather implementation. It does not establish fit for a future exact-gather or selective-arithmetic full-solver derivative. The next acceptance claim still requires a completed native solve and the unchanged independent endpoint gates.
