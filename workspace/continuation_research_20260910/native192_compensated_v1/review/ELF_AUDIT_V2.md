# Narrow saved-audit correction

The preserved v1 audit stopped before arithmetic replay with `No allocated
low-address sections`. `inspect_build()` scanned the post-runtime build tree,
including three generated files absent from the 78-image pre-runtime memory
record. The first rejected file was `generated/coord.elf`; all three generated
files have only null, string, symbol and note sections, with no nonempty allocated
section. They nevertheless contain PT_LOAD payloads.

| Generated file | Bytes | PT_LOAD count | Loaded file bytes |
|---|---:|---:|---:|
| coord.elf | 1,984 | 25 | 50 |
| default.elf | 52,720 | 25 | 50,786 |
| MEMCPY_XY_ROUTES.elf | 824 | 5 | 14 |

`default.elf` includes a 49,152-byte load at virtual address zero. These raw
headers do not establish which PE receives it or whether it overwrites compute
state. Absence of SHF_ALLOC sections must not be described as absence of loaded
bytes. This failure does not itself establish a compute SRAM overflow.

The separately versioned `audit_saved_v2.py` keeps all capture, arithmetic,
timestamp and custody functions unchanged. Its sole functional replacement is
the memory recheck: require exactly the 78 recorded paths plus the three known
generated paths; apply the unchanged original `inspect_elf()` to every recorded
image and require exact record equality; inventory every auxiliary section and
program header with payload bounds. No unexpected ELF is ignored. Generated
low-address and high-address loads are reported separately without a fit,
placement, overwrite or stack claim.

Five synthetic groups passed in `elf-tests-v2/result.json`. Tests cover malformed
headers/payloads, visible loads without allocated sections, changed/missing
recorded images, extra/missing auxiliaries, and exact AST equality of every v1
function except the revised `audit()` function. The earlier four-group receipt
remains in `elf-tests-v1`. Combined test CPU was 0.09375 seconds. A preliminary
read-only diagnostic command had a shell quoting SyntaxError before parsing any
ELF; the corrected command performed only header inspection. No arithmetic
replay or new actual audit was executed by this agent.

Frozen pins:

- audit_saved_v2.py: `a83b2d06cf2d22c0407f537a8e928a1e25576d225ccf56d07bc9e6315dcae0d5`
- generated_elf_inventory.py: `4518ec0da0de21580dac6f1a9c55dc79d4cbd165bf9479631f056bb2620d72ec`
- preserved audit_saved.py: `a23ab8df5abaa3574e68f25d9ef5111ac8536af7b3a9f4b59a7d8d0380097b84`

The parent must review and invoke the new saved-only audit separately. The
preserved failed result remains adverse audit evidence; no device retry is part
of this correction.
