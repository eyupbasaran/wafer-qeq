# Corrected saved-evidence audit gate

10 September 2026. The v1 failure and source remain preserved, as documented in
review/AUDIT_V1_FAILURE.md. No remote retry occurred or is planned in this
operation. This is a revised local examination of the same immutable capture.

Root read the full generated-ELF inventory helper, its five synthetic regression
tests, and the complete audit_saved.py to audit_saved_v2.py diff. The revision
retains every custody, capture, arithmetic, clock and result requirement. All78
recorded pre-runtime ELFs must reparse identically using the unchanged parser.
Exactly three known generated auxiliaries receive separate bounded-header and
payload inventory. No SRAM or placement conclusion is added for them. In
particular, default.elf has a49,152byte low-address PT_LOAD despite having no
allocated section-table entries; those are distinct ELF observations.

Five synthetic groups passed before a corrected actual audit. The AST regression
requires every existing function other than audit() to remain unchanged.

Frozen new SHA-256 identities:

- audit_saved_v2.py: a83b2d06cf2d22c0407f537a8e928a1e25576d225ccf56d07bc9e6315dcae0d5
- generated_elf_inventory.py: 4518ec0da0de21580dac6f1a9c55dc79d4cbd165bf9479631f056bb2620d72ec

All package, retrieval, fixture, driver, scalar-oracle and stage-replay pins from
AUDIT_GATE.md remain unchanged. Run one saved-only audit under local_once.py
with a120second whole-child CPU/wall bound, fresh review/actual-run-v2 and
review/actual-v2 directories, and no SDK/SSH/scientific-trajectory invocation.
Preserve the result regardless of outcome. This does not change the frozen
device program, inputs, numerical contract, tolerance or interpretation rules.
