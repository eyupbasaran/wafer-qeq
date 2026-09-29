# Post-closure handoff only

The frozen packing finalizer first joins runtime receipt/ACK and runs the complete raw audit. Its canonical result embeds the raw audit as `local`. Do not pass the outer final result directly to `compare_dense_saved.py`, and do not silently change that comparison's `native_custody_joined=False` field.

After successful collection + exact ACK, root runs `python -B BASE/packing_tax_runtime_v1/finalize.py` once through a fresh bounded capture. It writes `BASE/packing-tax-final-audit-v1/result.json`. If it fails, stop; no extraction or performance triage is admitted.

After authenticating that actual final SHA, root may run this additive extractor once:

    python -B BASE/packing_tax_audit_handoff_v1/extract.py --final-sha256 ACTUAL_FINAL_SHA --output BASE/packing_tax_falsifier_v1/raw-audit-v1

The extractor does not repeat the raw audit or modify its object. It independently rehashes all380 received output files and3 local fixture/oracle files, joins them to the canonical receipt/ACK, and preserves a separate extraction record. Use the SHA of `raw-audit-v1/raw-audit.json` printed inside its `raw_audit` identity:

    python -B BASE/packing_tax_falsifier_v1/compare_dense_saved.py --packing-audit BASE/packing_tax_falsifier_v1/raw-audit-v1/raw-audit.json --packing-audit-sha256 ACTUAL_RAW_AUDIT_SHA --output BASE/packing_tax_falsifier_v1/dense-comparison-v1.json

Run each command via the existing local_once.py120-second wrapper and a fresh capture directory. Existing finalizer, raw auditor, input fixture, decision thresholds and comparison sources remain unchanged. No command here launches SDK or SSH.

The comparison retains all14 cases, but seven RHS1 cases have the pinned same-owner dense-gather denominator; the seven RHS2 cases have no matched dense timing and remain descriptive. Local processing sums exclude metadata/entry validation and reset, which remain reported separately. NoC, horizontal transfers, callbacks/guards, arithmetic and solver cost are not included. The comparison is engineering triage, not whole-halo speedup, a formal lower bound, hardware performance or memory-fit proof. The extraction record supplies an external custody join without relabeling the frozen comparison's narrower scope.
