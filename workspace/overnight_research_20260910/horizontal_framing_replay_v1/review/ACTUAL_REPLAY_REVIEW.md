# Independent framing replay review

Both predeclared arms reproduce the same receive-stream corruption. Matching payload descriptor extents did not correct this replay. The failure occurs with one sender and one receiver, without the native bidirectional forwarding pipeline.

## Evidence and checks

The auditor independently constructs expected words from the four-coach contract and does not import the host driver's reference generator. Its 12 synthetic tests passed before the single actual audit. The audit authenticated the 12,006-byte package (`51378a2806eacd13d3ff9274fce7442baf6fd37645f62e3336cb92aac75a4fde`), all five packaged sources, launch intent, returned archive, all 77 retrieved files, preserved inventory, and per-array receipts. Source, driver and archive pins are recorded in `actual-audit-v1/report.json`.

One recorded compilation completed successfully. Both distinct runtime arms completed normally with content-failure exit 2, no timeout, no trace files, no monitor/termination error and no SDK stop error. These are recorded operation counts, not a global process census. Each arm returned all 536 output words and both four-word configuration echoes. Both echoes match. All 32 log records per arm are parseable and complete in each PE's local transition order; log transition fields agree with their raw readbacks. Global print ordering is not used to infer causality or performance.

Each arm has the same 60 output-word differences from its independent expected values: two header words, 21 row words, 28 value words, three status fields and six transition fields. Source output is exact. The sink has two raw headers above capacity, and its status correctly records two mismatches and two containment events. Both arms have identical headers, row/value arrays and transitions. Their status arrays differ only in the two expected mode fields.

Stored compute-image low-memory ends are 9,504 and 9,232 bytes. The maximum across all seven stored images, including memcpy edge programs, is 35,952 bytes. This is static section evidence, not a full stack or runtime peak measurement.

## First observed discrepancy

Coach 0, length 11 and source offset 0, is exact, including untouched receiver tails.

Coach 1 uses length 12 and source offset 3. Its expected row payload is:

`20, 19, 18, 17, 16, 15, 14, 13, 12, 11, 10, 9`

The captured row prefix is:

`20, 19, 18, 17, 16, 15, 14, 0, 13, 12, 11, 10`

The first discrepancy is the inserted zero at receive index 7. The following value buffer begins with raw word `0x00000009`, then the expected value words `0x3f802003` through `0x3f80200d`. The intended last value `0x3f80200e` is absent from this value receive. The next raw u16 header is 8,206 (`0x200e`), equal to that last value's low 16 bits. The fourth raw header is 12,297 (`0x3009`), also the preceding intended final value's low 16 bits.

These exact relationships support payload/header boundary displacement. They are not consistent with merely an erroneous host tolerance or source buffer contents. Later coaches run after bounded header containment and must not be treated as independent clean tests of their offsets.

## What this resolves

- The isolated mechanics reproduce the failure; native concurrency is not required for this reproduction.
- Equal TX/RX payload extents are insufficient in this test.
- The first observed data corruption occurs during a nonzero-offset u16 row transfer. This narrows investigation toward offset, packing, descriptor or emitted transfer behavior.
- The evidence does not identify whether the underlying fault is source usage, compiler lowering, simulator behavior or a documented unsupported case. It should not be attributed to the official SDK generally.

## Minimal proposed next control

Use a fresh replay build with the same four semantic row/value payloads, routes, queues, microthreads, DSRs, callbacks and receiver behavior. Keep the original transfer as one predeclared arm. In a second arm, copy the selected u16 row payload into a fixed scratch prefix and send it with source offset zero; keep f32 value transfers unchanged. Verify the scratch base address/alignment from its compiled symbol before describing it as aligned. Both arms must retain full source, received-prefix and sentinel-tail captures.

If the original arm still fails and the zero-offset copied-row arm passes, the intervention localizes an offset-sensitive row-transfer interaction. It would not by itself prove an odd-offset restriction or justify a full native repair. A fresh-context baseline is necessary because the added scratch array changes code and memory placement. An alternative two-session clean-start offset-0 versus offset-3 single-coach control can test the first divergence without contaminated later headers; it changes the source subrange unless semantic payloads are prepared accordingly.

No next experiment or source change was made by this audit. A later native modification would still require complete 192-row numerical qualification before performance measurement.
