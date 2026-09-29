# What outlining could change in the static capacity budget

This is a source/ELF accounting note, not a new compile, dynamic-memory
measurement, or proof that a larger system runs.

The acknowledged uncentered ABI8 compile has 35 compute images. Joining their
filenames against the full initializer audit gives `.text` from 38,388 to
39,264 bytes and low-memory end from 43,408 to 44,320 bytes. The largest compute
image is owner 34 (`bin/out_34_0.elf`): text 39,264 and end 44,320. The retained
reserve gate is 48,128, leaving 3,808 bytes at that worst current image.

Source records:

- Parent compile receipt: `f9e9115f2f4e8f7c17d45665b505d4b118195b009c8e181a6a54532f8b21ba6e`.
- `paired_auxiliary_source_v1/compile_control_v1/attempt-v1/retrieved/memory.json`:
  `94f523bbb2ab0d640bf3758d0dd6f5e3e161dafbbc80df62ffa00d615aa0be2e`.
- Its `initialized-memory.json`:
  `9bd9caf50ab84b0c0538632e6ddaab0c2d93096c7c913c1b58dbba976e8d7a45`.
- Parent full candidate: `193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946`.
- Existing 3000-row complete-row source manifest:
  `3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98`.

## Conditional larger-system accounting

The paired source declares two complete FP32 vector replicas, costing `8*N`
bytes per PE. With three rows per owner, the padded matrix stores `C` FP32
values and `C` uint16 column indices, costing `6*C` bytes plus the unchanged
four-word row pointer. These are declared object sizes; compiler placement,
alignment, task tables, control specialization and possible stack costs remain
additional considerations.

The retained 3000-row case uses `C=1310`; CHO105 uses `C=196`. Keeping the same
paired replica design therefore adds:

- Replica storage: `8*(3000-105) = 23,160` bytes per PE.
- Padded CSR storage: `6*(1310-196) = 6,684` bytes per PE.
- Combined declared increase: 29,844 bytes per PE.

If every other byte stayed unchanged, this would give `44,320+29,844=74,164`
bytes before outlining. At least 26,036 bytes would need to disappear to meet
the current reserve gate. That is about 66.3% of the present maximum text size.
The prospective 25% text target represents 9,816 bytes at this maximum and
would leave the same simplified 3000-row budget at 64,348 bytes, still 16,220
bytes above the gate. Geometry-dependent code could change these figures.

## Decision

Outlining is a credible way to recover useful static headroom for intermediate
sizes, provided the compiled result confirms it. A 25% text reduction alone
would not make the present two-replica full-row design fit the retained
3000-row case under the unchanged-storage scenario. Claiming a large-system
capacity solution would require an actual larger compile and likely further
changes to code size or vector ownership. The current experiment should be
reported as a narrowly isolated code-size improvement if it succeeds.
