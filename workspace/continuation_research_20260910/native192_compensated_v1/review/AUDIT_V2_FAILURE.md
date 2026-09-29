# Saved-audit v2 failure: auxiliary program-header convention

The corrected audit again stopped before arithmetic replay. Preserved
actual-v2/result.json records ValueError('Auxiliary load file bytes exceed memory
bytes'). Its parent returned normally with child returncode2 in0.992625seconds.
The v2 entrypoint and its first generated-ELF helper remain unchanged.

Read-only examination of all58 program headers and15 section headers across
the three generated ELFs found one filesz>memsz record:

- File: generated/MEMCPY_XY_ROUTES.elf, header index3.
- Type1, flags6, offset70, virtual address63488.
- Physical address131941396381699, file bytes6, memory bytes2, alignment2.
- Every declared program/section file-payload range is within its file.

The file SHA433b0907e7d809212fcf5196a64cabbae9b80f95e9ac023c302a530b7c209d89
also equals the preserved generated file in the earlier
overnight_research_20260910/native192_rowowned_timing_v1 device evidence.
This byte identity does not explain or qualify the loader convention.

The helper accidentally imposed a standard loader-semantic condition while
claiming to provide only a structural inventory of generated auxiliaries.
The next separately named revision must report this exact observation and
unknown convention without interpreting SRAM, placement or overwrite behavior.
Keep all file-payload bounds and exact closure/hash checks. Keep the unchanged
static parser and full record-equality requirements for the78 pre-runtime
images. No numerical or arithmetic acceptance condition may change.

There was no new SSH, compiler, simulator session or candidate trajectory.
Neither failed saved audit reached the independent arithmetic replay. They
are retained as audit-tool failures, not counted as successful qualification.
