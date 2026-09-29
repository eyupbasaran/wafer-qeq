# Checked packing workload and production-cost scope

23 September 2026. Source review and interpretation of preserved evidence only. No kernel, input, threshold, or experiment was changed for this note.

## Conclusion

The scalar/DSD experiment measures two checked packing implementations. It can reject the present checked scalar implementation as today's speed-first choice and compare the DSD copy mechanism under the frozen workload. It does not establish a lower bound on steady-state sparse packing, an integrated communication speedup, or a whole-solver result.

In the seven scalar RHS1 cases, metadata/entry validation plus reset accounts for 49.1–57.7% of the sum of measured segments. DSD adds complete descriptor-to-mask verification to the begin metadata interval. A DSD processing improvement accompanied by a metadata regression would support a better copy mechanism, not automatically a faster current implementation. These categories are not synonymous with removable overhead: metadata intervals also contain changing-input and current-entry safety checks.

## Work classification and timing boundaries

| Work | Measured location | What a production implementation would need |
|---|---|---|
| Mask tails, population counts, rank-prefix/count consistency and static index bounds | Begin metadata, `kernel.csl:68`, called before stamp 1 at line 169 | Setup validation can be reused only while topology, mapping, capacity and buffer interpretation remain immutable and authenticated. |
| Descriptor expansion checked against all 53 ordered mask-derived maps, offsets and unused descriptor storage | DSD begin metadata, `descriptor_copy.csl:19`; inserted immediately after metadata validation by `derive.py` | Can be performed once per immutable descriptor generation. Validate both supported RHS strides and all descriptor/address ranges. |
| Active input and stored-word normal/zero checks; canonical-zero/POISON rules | Initial row validation and compact-store processing, scalar lines 68–104 and DSD `copy_group` at line 80 | Input values change with each vector. These checks cannot be hoisted across vectors merely because the matrix and metadata are frozen. |
| Duplicate destination tests and validity updates | Own/received scatter processing, scalar `store` at line 93; DSD `copy_group` at line 80 | Dynamic coverage protection. Replacing it requires current-epoch exactly-once delivery, disjoint destination proofs and complete writes before consumption. Immutable descriptors alone do not prove actual execution. |
| Inactive input and unused packet-tail POISON checks | Begin/step metadata intervals, scalar lines 157–190 | Primarily qualification observability. Omission requires exact active lengths and proof that inactive/stale words are never consumed. |
| Compact/TX poisoning and valid-bit clearing | Reset intervals, scalar lines 171–174 and 191 | Diagnostic fills may be reduced under a stronger logical-extent/lifecycle contract. Current-epoch validity or an equivalent protocol remains necessary. |
| Mask scanning, rank/address calculation, DSD setup and selected-word copies | Processing pairs: own scatter, initial packs, received scatter/forward; scalar lines 175–177 and 192 | Real mechanism work, currently mixed with some of the safety checks above. The experiment has no network communication or overlap. |

Scalar forwarding does not finite-check every forwarded-only word at every intermediate owner. Compact stores do those checks; forwarding paths retain header/count/bounds checks. DSD store groups prevalidate a complete run before copying, while scalar error-side effects can occur term by term. Accepted output semantics are matched; the test does not establish identical side effects for every rejected input.

The host validates captures and complete words outside these device clock pairs. `compare.py:22` reports processing, metadata, reset and their sum separately. It explicitly sets `whole_entry_elapsed_measured=False` at line 57. Inter-stamp gaps, pre-first-stamp setup, post-last-stamp completion, host transfers and gaps between 350 streamed entries are not included. The sum of measured segments must not be called total runtime.

## Conditions for moving checks

Static validation can move to setup or authenticated host preflight only if the compiled/uploaded masks, counts, ranks, descriptors, buffer extents and compact-column interpretation remain unchanged during reuse. Revalidation is required after a relevant topology, partitioning, reordering, capacity or RHS-storage-policy change. Exported arrays are not physically read-only merely because the input archive is hashed. Initial/final readbacks establish boundary identities, not absence of transient mutation or corruption.

Changing vector words can potentially be checked once at their origins, followed by error agreement before consumption. Qualified exact integer copying and zero canonicalization would then preserve the checked word property. That is a different integrated input/transport contract; the present host-streamed microkernel does not establish it. Arithmetic overflow checks remain a separate requirement.

Per-vector duplicate/validity protection can be replaced only by a demonstrated protocol that rejects stale/duplicate entries and cannot proceed after a missing packet. Correct static maps do not establish callback multiplicity or delivery completion. Likewise, removing POISON fills or unused-tail scans requires exact lengths, complete current-epoch writes, no inactive-lane reads, no aliasing and safe send/receive retirement before buffer reuse. Any such change must disclose its changed fault-detection scope and be applied fairly to both compared implementations.

No such checks are removed, amortized retrospectively or assigned zero cost in the frozen experiment.

## Dense comparator is not an equal checked-workload boundary

The preserved dense interval starts at profile marker 3 after zero-fill and owned insertion and ends at marker 4 on entry to `finish_gather` (`vector_fill.../kernel.csl:136`). It includes the exact-copy gather engine but excludes input/CSR validation (`:100`), PRECHECK/READY, fill/insertion (`:479`), full-replica checking (`:139`), row arithmetic and DONE.

Consequently its approximately 31k-cycle interval excludes the approximately 93k-cycle full-replica scan paid by that implementation. Sparse processing includes bounds, duplicate and finite checks that dense gathering pays elsewhere or does not require under its fixed full-replication schedule. Even sparse processing versus dense gather is therefore not a same-safety-contract production comparison. The historical dense source also retains the identified implicit-RX/TX microthread conflict risk. Its observed correct output and timings remain preserved evidence; they are not qualification of a corrected production transport.

The comparison remains provisional engineering triage. A future steady-state comparison must separate one-time topology setup from each changing vector and use explicit, equivalent safety assumptions. It must also report persistent union-buffer/descriptor capacity and any extra traffic caused by reusing a union schedule across frames. Amortized setup alone does not establish a performance benefit.

## Source and evidence pins

Paths below are relative to `continuation_research_20260923/row_owned_1d_baseline_v1` (`ROW`); `PACK` means `ROW/packing_tax_falsifier_v1`. Line anchors above refer to these exact versions.

| File | SHA-256 |
|---|---|
| `PACK/native_preview/kernel.csl` | `382dd4f611c0e03f88e215ee1ed7e12729eed5c778a57a0aa8a656a3089afef6` |
| `PACK/native_preview/contract.py` (`load_fixture:29`, `validate_capture:67`) | `34d2b22005fa0e17e971d5256cad749504b92c26dbf3c41d2a1e80e953d22004` |
| `PACK/descriptor_dsd_preview_v1/descriptor_copy.csl` | `33e6705903294005fee45daf31ef378c8f2a70fc750fbf06d4bff3f5fd56b90a` |
| `PACK/descriptor_dsd_preview_v1/derive.py` | `b8f1924ce2bde551894c1e082e27b8d592500bd3bcc5460821b384606d8b05ac` |
| `ROW/vector_fill_source_v1/candidate-v1/source/kernel.csl` | `559c2d3451e41e50a6771756a79d0ee849425886b5d879c2d5ff758326304ca7` |
| `ROW/packing-tax-final-audit-v2/result.json` | `2666390be80587f2a9317eb4c0aafc36c6c26b62b3d967e7e2ccb70f0670bea8` |
| `PACK/raw-audit-v2/raw-audit.json` | `64d964ce6e687c2f1d2e3cdd7aab1cbadbafa12ec0faae597f62f933a4f9b8dd` |
| `PACK/scalar_dsd_comparison_v1/compare.py` | `d1c07ce028f683f80d6c20b41cdcefcc3f51ae0cf2d700bc6810a6e33019a4f6` |

The scalar runtime receipt is `71cc2252cfa13a5bb92e3885c7078a10ceb28d912d3b6d27516c18d7bc3afe63`. Full raw-clock comparison and static-memory details are retained separately in `PACK/scalar_dsd_comparison_v1/STATIC_MEMORY.md`. This note introduces no new native result.
