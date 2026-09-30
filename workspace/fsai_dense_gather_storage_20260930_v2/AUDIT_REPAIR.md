# Auditor schema repair, preserving the completed campaign

The first audit terminated at03:59:28 UTC, known exit1, with TypeError: duplicate
`candidate` keyword. The comparison formatter supplied a candidate label while
the gate dictionary already contained the candidate's three timing values.
This was after the endpoint/array-check loop but before a durable PASS receipt;
no accepted audit result is inferred from that partial execution.

`audit_v3.py` changes the label to `candidate_arm` and adds self/source binding
for this repair. No numerical check, timing calculation or gate changed. The
old auditor, failed capture, original campaign and all prior hashes remain.
One new full saved-output audit is admitted with the same600s envelope and
04:30 UTC absolute cutoff. No solver or factor campaign is repeated. A regression
test constructs the complete comparison dictionary rather than only its gate.
