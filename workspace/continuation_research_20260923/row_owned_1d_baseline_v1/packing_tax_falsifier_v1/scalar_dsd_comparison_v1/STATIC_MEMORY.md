# Actual linked microkernel memory

Both preserved compiler receipts and exact acknowledgements were verified. All six ELF files in each build were rehashed against the receipt, and the saved static-memory gate was replayed over the actual files. No compiler or simulator was run.

| Compute image `bin/out_0_0.elf` | Scalar, bytes | DSD, bytes | Change |
|---|---:|---:|---:|
| `.data.lo` | 56 | 56 | 0 |
| `.text` | 10,628 | 12,848 | +2,220 |
| `.data` | 72 | 76 | +4 |
| `.bss` | 15,804 | 20,916 | +5,112 |
| `.task_table` | 1,024 | 1,024 | 0 |
| Padding between allocated sections | 0 | 8 | +8 |
| Low-memory end | 27,584 | 34,928 | +7,344 |

The DSD ELF symbol table identifies `descriptor_words` as 5,004 bytes and `descriptor_offsets` as 108 bytes, both in `.bss`. Their 5,112-byte total exactly matches the BSS increase. The new eight-byte gap lies between the BSS end and the task table. The compute-image section changes account for the complete 7,344-byte increase.

All five SDK support images are byte-identical across the builds. Their maximum low-memory end is **35,952 bytes**, in `west/bin/out_2_0.elf`. Consequently, both compiler summaries have the same all-image maximum even though the compute PE grew by 7,344 bytes. The support maximum must not be presented as the compute footprint.

This is the linked footprint of one isolated packing microkernel with 834 descriptors and fixed MAX_RHS2 stride. It contains no matrix or full solver. Its 2,220-byte code increase cannot simply be inserted into a full-solver proxy: inlining, validation, task/DSR use and linking may differ after integration.

## Raw-clock comparison review

The comparison leaf's sums were checked against all 350 actual scalar timestamp arrays. Processing, metadata/entry validation and reset include every intended clock pair. The gaps between these pairs add exactly **4,935 cycles per case** in the scalar execution. For example, geometric owner 430 with one RHS has 1,364,140 summed segment cycles and 1,369,075 cycles summed across the first-to-last observable timestamp span of each entry.

The current field `sum_of_measured_segments` is accurate. It is not total entry elapsed time. It excludes inter-pair gaps, time-counter enable/clock reset before the first stamp, completion/status work after the final stamp, and host transfers and gaps. NoC, SpMV and solver work are absent. DSD gaps must be measured from its own raw clocks; scalar equality across cases does not establish DSD equality. Any future first-to-last span comparison should remain separate from the existing segment decomposition.

Scalar compile receipt: `d8a3f24f7bbbf67db14d68dbf0796c327bba117f88e6464dc9bd73a07e1bcaa8`. DSD compile receipt: `b5932caa6412b350258de1acc8dcb720f8793645d8f2577ae472a46543506458`. Scalar compute ELF SHA: `ac49bd5c6b8b360d244379dad74ccf3ba520ed9117e0a14e29ceeffdeba8ae7b`. DSD compute ELF SHA: `84921aceff998defd2bde1ad958af672f8b54cd35ad6e3f4fdf32e281e0a3487`.
