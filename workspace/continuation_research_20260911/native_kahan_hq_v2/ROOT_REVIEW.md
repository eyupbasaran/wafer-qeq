# Prospective root review

11 September 2026, approximately 18:30 UTC. Proceed with the one bounded
operation in PLAN.md after freezing a fresh package. No network connection has
occurred in this unit at this review.

Root verified all 12 unchanged deployable files against the v1 frozen manifest:
eight CSL files, simulator driver, ELF parser and two input-only fixture files.
The full local auditor is unchanged at SHA-256
d51c9ee99eb94ca5fbd2575b8fa77649a93bb2f06da043f81911832a900afb7b.
The driver is unchanged at
9a7324cebc98c8f10d0cc63c342ce7df176448856fc941bd44ca202d83af0203.

Root reviewed the complete transport diff: fresh namespace; runtime 240->480,
runner 540->780, transport 720->1020; generated bootstrap wait 540->780;
initial deadline margin 660->1015; GNU timeout 710->1010. Compile remains 180,
evidence 90, all teardown bounds and semantic gates unchanged. No other producer
changes. The 1015-second remote margin covers the GNU bound plus kill grace;
the local launch requires an additional margin beyond its 1020-second bound.

All 27 adapted mocked transport tests pass under one local 60-second watchdog,
exit 0 and known termination, 0.2427351 wall / 0.234375 CPU seconds. The two new
tests check nested teardown/evidence allowances and generated hardcoded bounds.
No test used SSH, compiler, simulator or scientific array operations.

Independent kernel review found no demonstrated source defect that should block
the unchanged six-call operation. V1's first three completion states and exact
arithmetic records pass; epoch 4 remains unknown. The observed full-session
planning estimate is approximately 391 seconds. The new 480-second runtime
budget is reasonable margin, not a liveness guarantee.

Reviewed transport SHA-256:

- launch_tiny.py: 0a88b6fe23002207bd3f25c274638630d6daaa11b017f73d91385c6b7cd27607
- remote_runner.py: deaa7d5b189465078080db4ed2a4652052899cf013b24062665b4ba4c901f0ef
- test_transport.py: 5f7401579acb974e7dc8ed5c2656da01f00d7a820e6030f674c001beac4b5e6d

Freeze with deadline 2026-09-11T19:15:00Z. Root alone may then dispatch one SSH,
one compile and one conditional simulator session in the fresh v2 namespace.
Preserve all previous namespaces and records. No retry or cleanup. On return,
require full process/ELF/trace/evidence closure plus the unchanged independent
six-call audit before accepting the instrumented intervals. A further failure
closes this operation; do not silently extend its bound or reduce its checks.

## Freeze and launch receipt

Package preparation passed with 14 entries plus package manifest, 93,434 bytes,
SHA-256 780e0815a01ae884e193801a1f8c869b36f9d4642125f205ae3ad894e5e9d8e7.
Root inspected its exact member identities and gate. At approximately 18:29:52
UTC the exclusive launch started its one SSH process. It reported authenticated
package acceptance and one bounded runner dispatch. That report does not itself
establish compile/runtime or numerical success; closure is in the later saved
launch and independent audit evidence.
