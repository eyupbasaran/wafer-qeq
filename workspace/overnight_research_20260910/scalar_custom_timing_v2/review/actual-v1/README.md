# Independent actual scalar-v2 audit

The actual audit passed once after the parent confirmed retrieval completion.
Evidence is in `evidence/result.json` (SHA-256
`cf9a31776a2aa18878b0a036ec4f0db3ab94823d30c8cbfaf6e582b9d700814f`).
The auditor neither imports nor calls the runtime driver, compiler or simulator.

It authenticated the launched package and all263 returned files, and checked
all144 raw records containing147,968 words. All174 operations and356 host-stage
markers match the fixed six-epoch sequence. Every matrix/input echo, local
protocol field, INIT result, callback/status counter and no-op sentinel passed.
All768 scalar results passed independently reconstructed exact dyadic bounds
and also matched the separate-FP32 split model bit for bit.

| Epoch | Body | Reference-PE interval, simulator cycles |
|---|---|---:|
| 1 | reset and INIT only | 7,621 |
| 2 | s | 164,859 |
| 3 | t | 161,770 |
| 4 | s | 161,770 |
| 5 | t | 161,770 |
| 6 | reset and INIT only | 7,621 |

All epochs are retained. The first scalar call differs from the later three;
these observations do not identify its cause. Reset-only intervals are reported
separately and are not subtracted to claim exact pure-kernel time. This is one
192-row principal-matrix arm, with no SDK speedup or end-to-end QEq claim.

All81 stored ELF images were independently parsed, including64 compute images.
Compute allocated low-SRAM section ends range25,168–25,696 bytes. These bounds
exclude a dynamic-stack/full-solver guarantee and do not certify an inferred
p_paddr coordinate encoding. The actual all-PE readbacks independently provide
the required output coverage. No trace streams were recorded.

The remote pre-runtime memory gate counted78 images, while the final audit
counted81. The three additions are generated coordinate, default-initialization
and memcpy-route images. All64 compute images and14 I/O/support images remain
unchanged. The maximum over compute and support allocated sections is35,952
bytes;25,696 is compute-only. See `ELF_RECONCILIATION.md` for exact filenames,
hashes, PT_LOAD limits, the high-address configuration-record caveat and why
these counts must remain separate. The immutable audit JSON remains unchanged.

Eleven offline negative-control tests passed in `test-evidence-v2`. The preserved
first test run failed only because the test author counted17 instead of16 D2H
fields: the correct expected totals are144 records and174 operations. This was
a test-only count correction before the actual audit, not an evidence or device
change. Audit source SHA:
`9472cc225903343117f0e166a2502b0bee183d687adc224abf90a7fc001d7ad2`.
