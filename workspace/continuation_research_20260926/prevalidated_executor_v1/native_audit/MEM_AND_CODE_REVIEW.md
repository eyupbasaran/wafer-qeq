# Compute-PE memory and dense code review

26 September 2026. Local inspection of retained compile artifacts only.
No compiler, simulator or network operation was performed by this review.

## Actual static memory

These ranges cover **exactly 1,000 owner-tagged compute ELFs per build**. Each
selected ELF was joined by filename, byte count and SHA-256 to its actual file,
compile receipt, memory record, all-owner initializer proof and compile admission.
The 14 east/west SDK helper images were excluded. Section and PT_LOAD endpoints
were independently reparsed from the selected ELF bytes.

All values below are bytes. The endpoint is the highest occupied low-SRAM
address, including padding and the task table, rather than a runtime peak.

| Compute-PE measure | Old checked dense | New prevalidated dense | New prevalidated sparse |
| --- | ---: | ---: | ---: |
| Allocated low-SRAM endpoint, min–max | 34,096–34,592 | 33,584–34,080 | 32,944–34,944 |
| PT_LOAD low-SRAM endpoint, min–max | 34,096–34,592 | 33,584–34,080 | 32,944–34,944 |
| `.text` size, min–max | 12,132–12,596 | 11,628–12,092 | 16,212–17,520 |
| `.data` size, min–max | 8,080–8,092 | 8,080–8,092 | 10,390–10,394 |
| `.bss` size, min–max | 12,728–12,740 | 12,728–12,740 | 5,052–5,980 |
| Minimum headroom below 49,152 | 14,560 | 15,072 | 14,208 |
| Minimum headroom below reserved 48,128 limit | 13,536 | 14,048 | 13,184 |

The original whole-build minimum of 1,024 and maximum of 35,952 include helpers;
they are not the dense compute-PE range. Sparse compact storage reduces BSS, but
its code and metadata cost more. Its new worst compute endpoint is **864 bytes
higher** than the new dense worst endpoint. This build therefore does not support
a lower worst-PE total-static-memory claim for sparse. Component extrema need
not occur on the same PE and should not be added together.

## What changed in the dense machine image

- Across all 1,000 matched owners, `.text` shrank by exactly **504 bytes**. The
  only nonzero-size function symbol whose size changed was `barrier_done`, also
  by −504 bytes. Its source calls the removed structural CSR scan during setup.
- Compute high-water endpoints fell by 512 bytes on 709 owners and by 496 bytes
  on 291 owners, reflecting placement/alignment as well as code size.
- All four initialized CSR/owner objects have identical payloads per logical
  owner. `csr_values` moved down by 504 bytes on every owner; initialized-object
  addresses changed on all owners. Data and BSS size distributions are unchanged.
- `exchange_stage_task` remains 2,756 bytes at the same address on every owner.
  Its source reaches `finish_gather` and the H-row computation. The row helpers
  have no standalone nonzero-size function symbol in these images. The stage
  function's raw byte hash nevertheless changes on all 1,000 owners.
- The admitted source text of `complete_rows`, `fp_add`, `fp_sub`, `fp_mul`,
  `checked`, `regular`, `finish_gather`, `transport_finish` and `transport_reset`
  is byte-identical between dense policies.

This establishes unchanged source arithmetic/order and a smaller emitted setup
function. It **does not establish identical H-row machine instructions**.
Changed data addresses can change encoded operands without changing the
arithmetic algorithm. No relocation-aware disassembly or instruction trace was
performed, so the raw-byte differences cannot be classified more narrowly.

## Fair interpretation of the coming comparison

Compare new dense against new sparse under the same prevalidated contract.
Report the root setup-plus-two-H bracket and its observed phases. A difference
from the old checked build is an execution-policy/implementation change,
including its code/data placement; it is not evidence that a new arithmetic
algorithm was introduced. Do not assume the row phase stays cycle-identical
merely because its source and enclosing function size stayed unchanged.

The artifact chain suffices for exact initialized payloads, owner attribution,
compute-only static endpoints and emitted section/function identities. It does
not prove peak runtime stack usage, a complete solver's memory fit, unobserved
runtime metadata persistence, physical placement, equal instruction sequences,
or any speedup. Native numerical acceptance and actual receipt/ACK joins remain
separate requirements.

## Inspectable evidence

- `MEM_AND_CODE_SUMMARY.json` (12,681 bytes), SHA-256
  `381ee90a6f6bf2d5c767b63f9c29748490a0dcbc8d34e4f13ede9cfafcaa2c11`:
  compact dense extrema, function comparisons, source equality and admission joins.
- `SPARSE_MEMORY_REVIEW.json` (336,159 bytes), SHA-256
  `f0f99f2d3fd81e9be4d63a72f059d3ba2dbd8a4efe2af61d84f9804ef9a4b969`:
  all 1,000 sparse identities and static-memory records.
- `MEM_AND_CODE_REVIEW.json`, SHA-256
  `dd7069747aa536e5108b9c667314b1c418ccacae112183bbc6a099ecfeb3b734`:
  retained detailed old/new dense per-owner section and function hashes.

Admission identities joined: old dense
`8b8f47f7c6e1a197a840d305cf67f99f603a6d9b486f70276cc2e8e0507aabdb`;
new dense `b5ef887bf5590432ca589ee914b14279c306c766a04a2a45458b3f67069ce412`;
new sparse `08f6fca7a4757731661a61bb94f12b3a37481916ac5074230dca36eb4492af71`.

The three bounded local captures are preserved in `memory-code-capture-v1`,
`memory-summary-capture-v1` and `sparse-memory-capture-v1`; all terminated with
exit 0. Candidates, admissions and original evidence were not modified.
