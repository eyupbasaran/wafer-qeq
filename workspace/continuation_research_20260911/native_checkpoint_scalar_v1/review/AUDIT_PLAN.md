# Independent scalar-tail qualification

This review separates two gates. Neither performs an H product, solve, new
reference calculation, or SDK call.

1. `audit_host.py` binds all 267 saved checkpoints through the three accepted
   predecessor audit maps. It checks original NumPy-association controls, every
   proposed vector/packet/mean/scalar bit, decisions, source-input repacking,
   charge-projection diagnostics, and the prescribed original-metadata selection.
   A changed charge projection is never paired with the old saved Hq.
2. `audit_device.py` binds the accepted host audit and selected input archive,
   then independently checks all six before/after captures and the exact 96
   transfer/launch receipts. It compares all numerical fields for all 64 PEs,
   preserves each field's mismatch count and first differing bits, checks the
   A repeat, input echoes, poison/reset, protocol counters and root clock. A
   correct scientific rejection is not a protocol failure.

Input padding is positive zero and excluded. Native diagnostic vector padding
is `0xdeadbeef`; the host model's corresponding padding is positive zero. Only
this explicit invalid-lane representation is remapped. All valid bits are exact.

The binary32 oracle imports the fixed earlier independent integer add/sub/mul
helper, then adds exact integer rational division and square-root midpoint
rounding. Ties round to even. Signed zeros are supported. This qualification
rejects nonfinite, overflow and every FTZ-sensitive operand or exact nonzero
intermediate; it does not assume device subnormal behavior. Zero denominator
returns the numerator; zero L1 requires every valid charge to be signed zero
and yields positive-zero xi. No tolerance or reciprocal/sqrt substitution exists.

Both entrypoints use the existing 170-second internal CPU/active-wall guard
inside the root-owned `local_once.py --limit 180` watchdog. The reused internal
guard samples at most 2 GiB RSS and 64 MiB audit output (stricter than 2 GiB).
Each writes only a fresh output directory. Source identities are bound before
work and postchecked; test and actual outputs remain separate.

The device entrypoint requires `--evidence-root`, `--host-audit`,
`--host-audit-sha256`, `--host-outer`, `--host-outer-sha256`, `--capture-sha256`,
`--result-sha256`, and `--output`. The parent independently authenticates remote
package/retrieval/compiler/process/ELF evidence. This script does not promote
those external checks from the existence of a successful runtime result.

Synthetic qualification: 10 exact/replay groups, 5 final host-adapter groups,
and 4 device groups pass. The device integration uses the real driver with a
fake SDK and synthetic arrays only. Earlier test receipts are preserved.

Even a full pass establishes this post-Hq scalar component on the saved corpus
and the two native stress inputs, not the pre-H charge projection boundary,
full-water matrix geometry, changed solver trajectory, chemistry accuracy, or
accepted-solve speed. Timing includes denominator setup and protocol windows;
it cannot be treated as a reusable pure checkpoint cost.
