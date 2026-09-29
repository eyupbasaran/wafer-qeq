# Additive inspection of the successful compiler output

The original operation remains `FAIL_INITIALIZERS` (return code2), receipt `2290b3db41813e110f462a6283590eaf52742da17e6479e92ae0d277bd6d1110`. Compiler return code0 and the existing static-memory PASS are preserved, not invented or relabelled.

The first checker assumed every ELF `NOBITS` metadata object must be supplied by the `memsz-filesz` zero-fill tail. This toolchain instead stores a complete low-memory file-backed PT_LOAD image containing these zero bytes. All 16 affected objects (144 bytes) have explicit file payload coverage. For example, owner0's `owner_tag`, SRAM address16328, maps to file offset17928 in the segment with virtual address0/filesz18640. No missing bytes are treated as zeros.

The additive checker reads those actual bytes, requires them to be zero, requires all full and partial overlapping file-backed views to agree, and then applies the original exact object digest, shape, nonoverlap, owner and all12-image checks. The original zero-fill-tail rule remains for that separate valid ELF form. Synthetic missing, nonzero, full-conflict and partial-conflict inputs are rejected.

This is a corrected saved-file format inspection, not a new compile or native execution. Runtime still must read and compare all six metadata arrays on all12 PEs before any entry and after the final entry. Candidate physical-coordinate decoding is descriptive only; the runtime owner tags establish placement separately. Compute-image memory and maximum including SDK helper images are reported separately.
