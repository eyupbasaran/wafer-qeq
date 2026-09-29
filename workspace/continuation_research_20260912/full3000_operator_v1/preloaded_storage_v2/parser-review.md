# Local initialized-storage requalification

The compiler completed successfully, but the original remote qualification
failed because its inspector required nine bare ELF object names. The actual
compiler names `y_rows_init_buf` as
`$$csl_base_address$$32$$y_rows_init_buf` in 80 images and
`$$csl_base_address$$33$$y_rows_init_buf` in 920 images. The other eight matrix
objects retain their bare names.

The original operation, files, receipt, and failed verdict remain unchanged.
This directory contains a separate local-only requalification. No compiler,
simulator, scientific entrypoint, or SSH connection was invoked.

## Narrow correction

The new standalone `elf_initializers.py` retains the original parser and
`inspect_build(build, manifest)` interface. Name resolution accepts only:

- One of the exact nine matrix names.
- A full string matching `$$csl_base_address$$[0-9]+$$` followed by one of those
  exact names.

Other prefixes, nondecimal markers, suffixes, trailing newlines, and unrelated
symbols are rejected. Multiple symbols that normalize to the same matrix
object are rejected, including aliases at the same address. The observed ELF
name is included in each object's `elf_symbol_name` evidence field.

All previous requirements remain: exact OBJECT type and extent, allocated
writable initialized PROGBITS storage, section/SRAM bounds, nonoverlap,
file-backed PT_LOAD coverage, exact per-array payload hashes, and unique
whole-tile payload attribution.

## Actual retained-build result

The full local replay passed for all 1,000 compute images. It matched all nine
arrays per image, covering 4,678,000 logical elements and 13,686,000 initialized
bytes. The complete proof is `initialized-memory.json`; its SHA-256 is
`a63629bae752b88b6a93aeed016a3867dc0485dd3da57bf8965a5c407c14e14a`.

`storage-certificate.json` binds the original receipt
`9358106a88f4946cd136af7168a7fd61e4388f7aa11cccea48cb3b8b3b459173`,
the corrected parser, the complete proof, and the preserved failed operation.
The bounded local qualification took 18.96 seconds. Six targeted parser tests
passed in 0.13 seconds; durable captures are in `qualification-v1/` and
`tests-v1/`.

This result establishes exact retained initialized storage. Actual runtime
loading/placement and numerical outputs still require the separate prospective
runtime gate. Physical-address decoding remains descriptive and is not used
as an authoritative placement proof.
