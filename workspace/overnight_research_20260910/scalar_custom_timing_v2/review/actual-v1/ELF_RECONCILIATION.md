# Pre-runtime versus final ELF inventories

The two counts describe different snapshots. They are not interchangeable.

| Snapshot / category | Image count | Maximum allocated low-SRAM section end |
|---|---:|---:|
| Remote `memory.json`, compute | 64 | 25,696 bytes |
| Remote `memory.json`, memcpy/I/O support | 14 | 35,952 bytes |
| Remote `memory.json`, combined before runtime | 78 | 35,952 bytes |
| Final retrieved compute and support images | 78 | 35,952 bytes |
| Additional final generated images | 3 | No SHF_ALLOC sections |
| Final independent audit, all stored images | 81 | 35,952 bytes over allocated sections |

The three exact additions are:

| File under `build/generated/` | SHA-256 | Observed loading records |
|---|---|---|
| coord.elf | 4c438368c489700be9499d3ff92ed66a337cfba3b6a39402d8aa1d842bb68498 | 25 PT_LOAD records at virtual addresses63,626 and63,628; no low-SRAM load |
| default.elf | 3ac83e67e4cc3af62b76d1080fc013d22f5549f7b227c95e86501f6ba5346bf3 | One low PT_LOAD at0 with file/memory size49,152, plus24 high-address records |
| MEMCPY_XY_ROUTES.elf | 433b0907e7d809212fcf5196a64cabbae9b80f95e9ac023c302a530b7c209d89 | Five high-address PT_LOAD records at63,488 and63,498; no low-SRAM load |

`remote_runner.py` invokes the static gate immediately after compilation and
before invoking the SDK driver. The three generated files are absent from the
authenticated pre-runtime gate inventory and present in the final retrieved
tree. This establishes the inventory difference and is consistent with runtime
generated configuration/initialization. It does not identify the exact SDK
instruction or internal stage that created each file.

All78 pre-runtime image hashes and sections match the returned images exactly.
The three extras were independently parsed by the actual auditor as well. Their
section/program-table and file-payload bounds pass. The low load in default.elf
ends exactly at49,152 and does not cross the SRAM address range. This full-range
initialization image is not an additional allocated application section and is
not added to application static-byte totals. No inferred overlay or coordinate
semantics are treated as a memory proof.

One MEMCPY_XY_ROUTES high-address record has file size6 and memory size2 at
virtual address63,488. The auditor preserves this observation. It does not
apply ordinary low-SRAM segment rules to this SDK configuration address range,
and it does not claim independently proven loader/configuration semantics.

The35,952-byte maximum comes from support images
`build/west/bin/out_5_0.elf`, `out_6_0.elf` and `out_7_0.elf`. The compute-only
maximum25,696 has23,456 bytes remaining to the SRAM address limit; across
compute and support allocated-section images the corresponding difference is
13,200 bytes. Neither difference is a certified dynamic-stack allowance.

This omission is acceptable only for the explicitly scoped **pre-runtime stored
application/support static gate**, followed by the post-runtime generated-image
audit. It would be inaccurate to say the pre-runtime gate checked all81 final
images or certified all runtime loader semantics. For future automated final
reports, retain the two-stage counts and generated-image checks explicitly.

No runtime or actual audit was rerun. This reconciliation reads the existing
authenticated report, remote memory receipt and three preserved ELF headers.
