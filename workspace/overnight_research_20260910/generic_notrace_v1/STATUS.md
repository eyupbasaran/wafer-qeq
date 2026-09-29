# Same-binary trace-suppression control passed

One fresh compiler-free operation completed with one simulator session.
All 91 device/build files and the fixture are byte-identical to the preceding
generic64 case. The runtime driver's only change is the trace-suppression
constructor option. The independent actual audit checked all 110 returned files.

All 13 readback arrays, totaling 20,032 words, are bit-identical to the prior
run. The unchanged validator passed all 18 checks and 1,536 numerical values.
No trace directory or trace files were present after completion. No timeout,
trace-threshold event, monitor error or termination error occurred.

Selected returned payload totaled 6,339,225 bytes; the compressed archive is
1,920,843 bytes. The original 5.21-GB trace streams remain preserved. Runtime
orchestration lasted 61.32 seconds; this is not a device-performance result.

Evidence: `review/actual-audit-v1/result.json` and `device-evidence-v1/`.
Package SHA-256:
`03b6644c4fdf63173d925cbf15ee23ec6e8bb569357e205986e0a472b65efa3c`.

This qualifies actual trace suppression on the authenticated installed SDK
for this case. It enables the bounded full-water correctness operation;
full-size resource fit and runtime completion remain separate gates.
