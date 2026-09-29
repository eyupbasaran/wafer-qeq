# Generated auxiliary inventory: second narrow correction

The preserved v2 saved audit stopped before arithmetic. Its auxiliary inventory
incorrectly imposed the conventional `p_filesz <= p_memsz` loader constraint on
SDK-generated files. This constraint belongs to the unchanged original compute
parser; its applicability to these generated auxiliary files was unverified.

Before this correction, all 58 program headers, all 15 section headers and all
ELF header fields in the three authenticated generated files were inspected
read-only. Every declared program and section payload lies within its file.
Exactly one program header has `p_filesz > p_memsz`:

| Field | Observed value |
|---|---:|
| File | generated/MEMCPY_XY_ROUTES.elf |
| Program-header index | 3 |
| Type / flags | 1 / 6 |
| File offset | 70 |
| Virtual address | 63488 |
| Physical-address field | 131941396381699 |
| File bytes / memory bytes | 6 / 2 |
| Alignment | 2 |

No header has zero `p_memsz`. The file's SHA-256 is
`433b0907e7d809212fcf5196a64cabbae9b80f95e9ac023c302a530b7c209d89`.
The parent independently reports this is byte-identical to the earlier qualified
native192 row-owned timing run's generated routes file. That observation provides
context, not a proof of loader semantics, addressing or successful writes.

`generated_elf_inventory_v2.py` now separates structural inventory from loader
validation. It records every raw field, allocated section amounts, declared
PT_LOAD file/memory amounts and all file/memory discrepancies. It bounds the
bytes it reads and explicitly sets `loader_semantics_validated=false`. It makes
no SRAM-fit, placement or overwrite claim. The SDK interpretation of the 6/2
header remains unknown. All 78 recorded pre-runtime ELFs still pass through the
unchanged original parser and must equal their complete original records.
The extra ELF set must still be exactly the same three generated paths.

The new audit entrypoint differs from v2 only in its pinned inventory helper,
revision label and explanatory comments. Capture, numerical replay and clock
functions are unchanged. Six synthetic groups passed once in `elf-tests-v3`:
0.046875 CPU seconds and 0.051305 internal wall seconds. Tests explicitly preserve
6/2 and 6/0 raw conventions while rejecting an out-of-file payload. All prior
code versions and failed actual-audit records remain intact. No actual arithmetic
replay or new saved audit was executed by this agent.

Frozen entrypoint SHA-256:
`87120b92c1c1039647c83ecb6315b35de9b6b3461b937ce77820e1fe81dd74a6`.
Frozen inventory helper SHA-256:
`5e367b0ead9d4a6afe9a869fc04c2dc41ff683d6395252238fbc4b4ceba8c5a4`.
