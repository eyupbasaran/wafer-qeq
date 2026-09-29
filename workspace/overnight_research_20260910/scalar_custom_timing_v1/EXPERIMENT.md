# Scalar custom kernel with common resident timing

Prepared2026-09-10 00:02UTC. One fresh operation will qualify the fixed
192-row/64PE scalar checked kernel described in design/CONTRACT.md.
Six epochs: reset-only,s,t,s,t,reset-only. No epochs are discarded.
All inputs use the same frozen principalH32 and exactdyadic s/t vectors.

The original paired correctness kernel remains unchanged. This derivative
visits each nonzero once, retains protocol/coverage checks, and has no second
RHS lane or extra full-CSR pass. Native comparison is not yet available.

Hostfixture v1 had an incorrect expected final phase-collective tuple; it is
preserved. Fixturev2 changes only that expectation to the source's [64,768,0].
Manifest28a40b540611ad585286c59fddebfb899ba412eb1a482285d87d64fee2b0c986;
arrays93628bytes/0c291438300ad21488e60f321a47d49319909f2d9ce3ca0e984f09ba8a479b2f.
Eight root driver tests and seven independent source/fixture-model groups pass.
The first root test run's manual word-total assertion was wrong by12800words;
its unchanged protocol produced146816words. The corrected test is preserved
separately. Expected protocol:138 rawrecords,168operations,344hoststages.

One compile180s; static-memory/parameter gate; one conditional runtime600s;
bootstrap870s and SSH1020s including bounded retrieval margin. Existing
sampled trace16MiB/log1MiB limits, owned-process reaping and05:00UTC deadline
guards remain. Fresh remote /home/ubuntu/qeq-scalar-custom-timing-20260910-v1.
No retry, cleanup, fullwater, fullsolve or physical-device execution.

All nonclock fields must match the prospective contract. Every actual scalar
product uses the exact dyadic common bound gamma_max(34,2*row_nnz+1); a split
FP32 bit-reference is an additional diagnostic, not the acceptance threshold.
All root time words and per-PE hook/epoch/completion counters are retained.
TSC resets before each epoch's PRECHECK, never between its two endpoints;
equal clock pairs across different epochs are allowed. Reset-only intervals
are reported directly and are not subtracted to manufacture pureSpMV cycles.

Independent final host/runner review and source freeze are launch prerequisites.
Any numerical/state or bounded-runtime failure is preserved and reviewed before
another namespace or policy is proposed. No speedup is inferred from this arm
alone or from removing diagnostic work in an older implementation.
