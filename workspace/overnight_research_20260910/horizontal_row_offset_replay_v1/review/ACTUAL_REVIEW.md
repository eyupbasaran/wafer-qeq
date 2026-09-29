# Independent offset-zero scratch control result

The scratch intervention passes this isolated test. In the same compiled binary, the original-offset arm reproduces the prior corruption and the offset-zero u16 scratch arm is exact.

The independent auditor authenticated package `214d028f911e74d92cef7820a51f5ee06aa66ba11d5a0ddcee344fb6de1201d9` (12,586 bytes), all five pinned sources, launch intent, returned archive `659b67c2d11e52af3152b08f248f7737f185e6c6b98441f7a8f06ea8e48d9560` (72,142 bytes), all 81 retrieved files, preserved inventory and raw receipts. Its 14 offline tests passed before one actual audit. See `actual-audit-v1/report.json` for the full checks.

The recorded compilation succeeded. Both predeclared runtime sessions completed, with exit 2 for the content-failing original arm and exit 0 for the scratch arm. No timeout, monitor/termination error, SDK stop error or trace file was observed. Orchestration durations are not device performance measurements.

Mode 0 has exactly the same 60 erroneous output words as the prior replay: two header words, 21 row words, 28 value words, three status fields and six transition fields. Its first row difference is coach 1, receive index 7: zero instead of 13. The next headers are 8,206 and 12,297. Its sink records two clamps and two errors.

Mode 1 matches all 736 captured words: 728 completed output words, including all original/source/scratch/receiver arrays and tails, plus eight words from both configuration echoes. Both PEs complete all four coaches with zero clamps and zero errors. All 32 log records in each arm are complete, parseable in local order and consistent with raw transition records. The scratch histories are exact and bit-identical across the two arms, including the unused receiver's poison region.

Stored compute-image low-memory ends are 9,808 and 9,952 bytes. The maximum across all seven stored images remains 35,952 bytes, including a memcpy edge program. This is static section evidence, not a runtime stack guarantee.

The intervention supports sending the selected u16 rows from an offset-zero prefix under the tested toolchain and simulator. It does not establish an alignment prohibition, prove a compiler/simulator defect, qualify concurrent native forwarding or justify a speed claim. Complete native 192-row qualification is the next gate.

## Compiled-address refinement

The new sender ELF `build/bin/out_1_0.elf`, 35,216 bytes with SHA256 `3ff6ed7d4a68f8e4411929b5298122f95acf2f68c0ba5e5e0241a00c0399d1cc`, matches its retrieval receipt. Its symbol table gives `row_scratch=7904`, `rows0=8336`, `rows1=8384`, `vals0=8432`, `vals1=8528`, `len0=8624`, `len1=8628`, in byte addresses. Scratch happens to be 32-byte aligned in this build; the source declaration does not promise this for future builds.

The original arm's coach-1 payload starts at 8342, still 2 modulo 4. Its first erroneous expected source element, `rows0[10]`, is address 8356, which is 4 modulo both 16 and 32. The first replay placed that same first-error element at address 7648, on both boundaries. The error stays at payload index 7 despite the changed absolute address. Consequently, an absolute 16-/32-byte memory-boundary explanation is not supported across these two builds. Offset/half-word-start or transfer-relative packing interactions remain hypotheses; this observation does not identify a rule or defect.
