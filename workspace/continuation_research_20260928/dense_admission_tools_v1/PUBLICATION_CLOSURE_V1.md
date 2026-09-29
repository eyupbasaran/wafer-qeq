# Actual local publication closure

**PASS: read-only independent closure of root's published compile admission.**

- `admission-v1/admission.json`: 297,807 bytes; SHA-256 `b03119a35a18662d3266cf237ad3048d60cbfb104b73fcbfa7eb1bc190bd0ef6`.
- The publication directory contains exactly that file and its 17 declared evidence files, with no subdirectories. Every evidence size/hash matches the admission.
- All 1,004 source and 1,018 build inventory entries join both the pinned static-proof inventories and original compile-receipt file entries. Compiled RPC identity matches the published `actual-rpc.json`.
- All six published ACK capture artifacts match the preserved originals exactly. The ACK result's job and receipt join the admission; its source, intent, stdout, stderr and terminal transport are preserved.
- `publication-capture-v1` records the reviewed assembler with the exclusive `admission-v1` output path, one process, return code 0, known termination, empty stderr, and matching publication stdout. Wall time: 3.842828 seconds. Captured result SHA-256: `43fe76dcf5552730cad3d3f994bd0165383ae72098325c810d674089921a61ba`.
- Assembler SHA remains `44f05a75b9e933dbdaeb5845e85d534c372f327ab282456e626abddbe8df2bbf`; test SHA remains `1b7841ac9607d74c5d36461eb7aa45a3eb7e7480a5de06709d9140b67d5c9524`. Neither frozen source nor tests were edited.

This closure read and hashed published/preserved records and compared their inventories. It did **not** rerun `verify()`, the static initializer auditor, a solver or reference calculation, and invoked no SDK, network or VM operation. It does not add a new inspection of all physical ELF contents beyond their joined retained identities.

The published document is **historical compile admission only**. Runtime admission, loaded placement, dynamic stack proof, compiled scalar qualification, numerical acceptance, performance, complete runtime CSR-tail persistence and dynamic ELF-symbol-address replay remain false. A separate future runtime authorization and custody contract are still required.
