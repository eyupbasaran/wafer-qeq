# Deferred recovery-aware acknowledgement and audit

These adapters consume only a completed `recovery-v1` from the reviewed read-only retriever. The original runtime transport result remains `FAIL_TRANSPORT` and is pinned by its original identity. No successful original result is required or synthesized.

`recovered_evidence.py` rechecks the original intent, failure, bootstrap, preparation, source helpers and recovered query. It requires `PASS_RECOVERED_COMPLETE_RETRIEVAL`, exact old manifest/command/deadline bindings, the existing complete receipt, closed retrieved inventory, preserved package hashes and resolved original process-group custody. The unchanged original receipt verifier is replayed. Classified original preflight/runtime/post-runtime failures remain admissible evidence without any claim of scientific success.

`acknowledge_recovered.py` uses the original remote ACK query byte-for-byte. Only local verification reads recovered evidence, and the new local ACK intent records recovery provenance. The result goes to this directory's fresh `acknowledgement-v1`; all old ACK helpers and directories remain untouched. It performs one explicit connection only if invoked after review. The original remote operation acknowledges exactly the existing receipt, verifies there is no live compute work, and cancels the acknowledgement-triggered shutdown countdown. It never re-executes science.

`finalize_recovered.py` is local only and requires the completed recovered receipt plus that exact ACK before creating `final-audit-v1`. It retains the original compile/ELF/CSR gates, canonical package validation, raw wire audit and numerical terminal audit. The successful-readback numerical section is byte-identical to the original strict finalizer: online5e-7, independent residual1e-6, charge error1e-6 and neutrality2^-24 are unchanged. Original classified operation failures receive an explicit acknowledged-failure report, without pretending that an endpoint audit occurred.

The report carries separate original transport failure, recovered receipt and ACK provenance. Recovery does not convert an incomplete trajectory, timeout or reported solver error into an accepted solve. Existing limitations remain: captured terminal arithmetic replay is conditional, no full trajectory replay or full gather/persistence proof is added, and no performance claim follows.

After successful recovery and separate parent review, prospective commands are:

```
python -B acknowledge_recovered.py --receipt-sha256 <actual-recovered-receipt> --review
python -B acknowledge_recovered.py --receipt-sha256 <actual-recovered-receipt> --acknowledge-approved
python -B finalize_recovered.py --receipt-sha256 <actual-recovered-receipt>
```

No actual receipt is frozen in these sources. Creating or testing the adapters invokes none of these operations. The current recovery connection is owned by the parent.
