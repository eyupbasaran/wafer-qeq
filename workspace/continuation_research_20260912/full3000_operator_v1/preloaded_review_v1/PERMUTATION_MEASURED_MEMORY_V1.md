# Measured memory reduction for the seed0 candidate

The compiled candidate reduces the worst static endpoint from **48,320 to
43,616 bytes**, leaving **5,536 bytes** below the 49,152-byte limit. The initialized
identity baseline leaves 832 bytes. This is a measured linked-storage gain of
4,704 bytes at the limiting image.

The comparison covers all 1,000 images, paired by the authored logical owner
identified from each exact nine-array payload. It replays both complete memory
gates and all initialized matrix bytes. It does not rely on ELF filenames as
physical-placement evidence.

| Quantity | Change in every paired image |
| --- | --- |
| `.text` size and start address | Unchanged in all 1,000 |
| `.data.lo` size and start address | Unchanged in all 1,000 |
| `.data` start address | Unchanged in all 1,000 |
| `.data` size | 4,712 bytes smaller in all 1,000 |
| `.bss` size | Unchanged in all 1,000 |
| `.bss` start address | 4,712 bytes earlier in all 1,000 |
| `.task_table` size | Unchanged at 1,024 bytes in all 1,000 |

The two capacity-dependent matrix objects account for 4,710 bytes per image:
`mat_vals_buf` falls from 8,660 to 5,520 bytes and `mat_rows_buf` from 4,330 to
2,760 bytes. The previous two-byte gap between `mat_rows_buf` and
`mat_col_idx_buf` disappears in every image, explaining the measured 4,712-byte
`.data` reduction. All seven other matrix object sizes and all nine ELF symbol
spellings remain unchanged. Their addresses move consistently with the shorter
backings; no unexpected matrix-layout change was found.

Static endpoint reductions differ only because the task table remains aligned
to 16 bytes. In 524 images the gap before it grows by eight bytes, so the endpoint
falls by 4,704 bytes. In 476 images the gap shrinks by eight bytes, so the endpoint
falls by 4,720 bytes. The observed gap transitions are 0→8 (426 images), 4→12
(98), 8→0 (297), and 12→4 (179). The candidate's limiting logical owners are
519, 559, 719 and 759, corresponding to authored coordinates (39,12), (39,13),
(39,17) and (39,18).

No readonly non-code storage or complete large-array duplicate byte pattern was
found. The duplicate scan does not exclude fragmented or encoded copies. Equal
code sizes do not assert equal machine-code bytes: data addresses and compiled
capacity constants may require different instructions or relocations.

## Interpretation

This is a concrete improvement in the current operator's storage fit, produced
by a standard symmetric permutation and lower uniform block capacity. It gives
the next resident-solver integration a larger static budget. It establishes
neither full-solver fit nor a speed improvement. Additional solver code, state,
stack and runtime behavior still need their own checks. The result concerns this
single frame and exploratory seed0 ordering; it is not a general scaling claim
or a new partitioning algorithm.

Evidence: `permutation-memory-compare-v1/result.json`, SHA-256
`9aabf4c77311bfa4e951b14406eb0b1e9eab1e9eb3ad1c75fe0e856eb048f900`;
candidate compiler receipt
`f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72`;
initialized baseline receipt
`9358106a88f4946cd136af7168a7fd61e4388f7aa11cccea48cb3b8b3b459173`.
The original failed baseline initializer-inspector status is preserved; its
exact stored bytes were subsequently qualified by the separate storage-v2 proof.
