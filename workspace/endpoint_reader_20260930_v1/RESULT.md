# Seven preserved QEq endpoints rechecked without the SDK

The compact reader successfully recalculates the fixed numerical acceptance
metrics for one water3000 dense solve and all six preserved CHO105 control runs.
It reconstructs both represented operators from their initialization fixtures,
rechecks the saved FP64 references, and decodes 35 selected raw transfers.
All 24 mutation and boundary tests pass. The extracted ZIP also passes the
reader and all 24 tests from its own directory, without old auditor imports.

The ZIP is **13,290,546 bytes** and contains 93 members. It is a selected
endpoint-review subset, not the complete research archive. Broader numerical
audits, context records and limitations are included; full native custody,
all raw transfers and the entire recurrence are not re-audited by this reader.

## Exact reviewer entry point

Archive: `release-v1/QEQ_REVIEW_COMPACT_20260930_v1.zip`

Archive SHA256:
`c42935057690c2f2e18dd040b8e788645b95aa49a291e89c134c89998b765f6b`

Extract and enter `qeq-compact`, then run:

```text
python -B verify.py --manifest-sha256 31fb21bea5489b609adc752c12565c4140e9937823e11fe35a36a7b1217a922a --output my-result.json
python -B test_verify.py --bundle . --manifest-sha256 31fb21bea5489b609adc752c12565c4140e9937823e11fe35a36a7b1217a922a
```

The tested environment is Python 3.11.7 and NumPy 2.4.4. This is local endpoint
analysis, not a new simulator run. The recorded reader times are not solver
performance. `verify-result-v3.json` and `extracted-verify-result-v1.json`
record the two locations; their scientific values agree. Each command used
the unchanged 180-second maximum and terminated normally.

## Scientific conclusion unchanged

The large solve remains numerically accepted, but no matched full-size speedup
is established. CHO selective versus ordinary remains only 30 cycles, or
0.0008590566 percent, on the observed historical runs. Selective saves
5.8278915 percent against the best preserved accurate control, a narrower
denominator that cannot support a general performance claim. The ordinary
control has one repetition and retains selector/correction storage.

The reader exposes the available evidence and rejects inappropriate comparison
denominators. It does not establish publication readiness. The claim matrix
in `bundle-v3/CLAIMS.md` identifies what remains missing. Both unsuccessful
development versions and their failure logs remain preserved; no historical
source, evidence, numerical gate, or timing boundary changed.
