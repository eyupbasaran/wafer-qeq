# QEq raw endpoint reader

This compact private-review artifact recomputes the fixed acceptance metrics
from preserved raw charge transfers for seven Cerebras simulator runs. It needs
Python and NumPy, but no Cerebras SDK, cloud VM, credentials or solver execution.
It is a selected endpoint evidence subset, not the full research archive.

## Run locally

Use the SHA256 value for `MANIFEST.json` from the accompanying release receipt.
Keep that value outside the extracted directory as the integrity anchor. In the
bundle directory, run:

```text
python -B verify.py --manifest-sha256 <MANIFEST_SHA256> --output my-result.json
python -B test_verify.py --bundle . --manifest-sha256 <MANIFEST_SHA256>
```

The output path must not exist. Python 3.11 is the tested interpreter; the
release result records the actual NumPy version. `requirements.txt` declares
the small dependency surface, not a claim that every listed version was tested.
The reader only reads evidence and optionally writes its result. The tests use
temporary synthetic mutations and never change historical evidence.

## What is recomputed

The reader reconstructs both represented operators from the original full
initialization fixtures. It rechecks the existing FP64 references against KKT
and neutrality, without solving new reference systems. It decodes five raw
terminal transfers per run, binds them to capture records and the aggregate
capture, verifies the online acceptance fields and method counts, and converts
charges to original atom order. It then recalculates the projected residual,
maximum charge error, scaled neutrality and common-root cycle bracket.

The seven cases are the accepted water3000 ABI27 dense cold solve and all six
preserved CHO105 controls: ordinary ABI32 once, selective ABI30 twice, accurate
ABI30 twice, and selector-free accurate ABI29 once. The earlier saved numerical
audits bind the captured sessions. They are not imported as executable code.
The new reader checks agreement with their conclusions after recalculating
the endpoint, rather than treating a saved PASS field as the calculation.

The root bracket includes cold setup and solver work, but not the initial BOOT
reduction or final broadcast tail. It is not host-to-return latency. CHO control
comparisons use the same problem and bracket; they do not establish a matched,
contemporaneous causal speedup. The ordinary binary still retains selector and
correction storage and has only one run. All CHO frames were already exposed.

## Interpretation and limits

The accepted full-size endpoint is evidence of one successful simulator solve,
not a full-size speedup. The strongest accurate SDK two-H control remains faster
than custom dense and sparse controls; no matched accepted full-size SDK solve
is available. The CHO selective result must be compared with both the accurate
and ordinary baselines, not only the more favorable accurate denominator.

This reader does not replay the entire recurrence, intermediate H products,
native communication, division or square-root behavior. It does not re-audit
every raw transfer, ELF, receipt, ACK, process or original compiler invocation.
The CHO aggregate contains full matrix readback; the water capture does not
establish full runtime matrix persistence. Saved custody records are included
for traceability, not revalidated as complete native custody. All original
limitations in the saved audits remain applicable. The reader is a new code
implementation by the same author using the same frozen data, not an external
independent review.

The water aggregate only preserves initial pilot status among the three initial
fields inspected here; it has no initial charge-vector or scalar readback. The
CHO aggregates preserve all three. This is an explicit water readback limit,
not a reason to assert unobserved cold vector contents.

The complete water reference archive is retained byte-for-byte. Extra arrays
in that archive are not used as a solver trajectory or as endpoint outputs;
only `q_reference` and `kkt_reference` enter the reference check. No reference
data was uploaded as input to these native solver runs.

Public redistribution rights remain unreviewed. Keep this package and all
source-derived data private. A correct compact artifact improves auditability;
it does not itself establish novelty, publication readiness, or a new accepted
scientific result. Host-benefit failures and compile failures remain in the
full private repository and are not rerun by this endpoint reader.
