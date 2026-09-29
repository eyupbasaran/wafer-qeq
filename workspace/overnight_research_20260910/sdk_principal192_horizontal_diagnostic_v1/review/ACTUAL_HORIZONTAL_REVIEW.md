# Returned horizontal diagnostic: explicit header mismatch

## Result

The instrumented SDK-derived SpMV again fails to complete within the 180-second runtime bound. The new records show **incorrect received coach lengths**, not just absence of progress. There are25 adjacent sender/receiver header mismatches; each mismatched received length exceeds the24-element buffer capacity, while the sender's recorded corresponding header length is6–15. This is evidence of framing or transfer-state corruption. It does not establish which instruction or porting change caused it.

No y result was returned. This run qualifies neither SpMV numerics nor performance. Do not increase the runtime to treat these impossible lengths as legitimate long messages.

## Authenticated capture

`review/actual-horizontal-report-v1/report.json` was generated once by the locally tested parser. Its12 tests pass in `review/parser-tests-v1`, including an independent sequential sparse-coach forwarding model.

- Package:110,828 bytes, SHA-256 `57bc070cc00e8296b152e11d5e21a5e2a85562cf2725ac879f23e0f5cef667dc`.
- PE source: `1e8bb20d9da9ee6497fc5dc77ee5c3cb22ec2875608f9aab3fd06843cad76fa0`.
- Log:136,226 bytes, SHA-256 `655bdad59b6d58b3f26a09a5dfdac27e2040c24feb9f5c5dfd635f95568092d4`.
- Returned archive:731,029 bytes, SHA-256 `5c24fab509fc1884a4ad493280a6ac84e832845a8f2d7801246dd718eaf820b5`.
- 85 retrieved files reconciled with manifest, packaged inputs/source and preserved inventory. Exact first-s fixture and arrays unchanged from the preceding diagnostic.
- Runtime returned-9 after190.002 host seconds including termination grace. No log/trace threshold, monitor, termination or trace-inventory error was recorded.

## What the records show

There are3,856 valid records from64 PEs, no malformed record, no shared-sequence discontinuity, and no cap marker. The951 prior milestone records have the same event totals as the preceding phase diagnostic. All64 PEs complete the observed vertical/reset/local gates and enter horizontal reduction; only `(5,1),(6,1),(7,1)` reach the pre-callback milestone.

The parser compares each observed horizontal transition with a deterministic FIFO coach model derived from the authenticated row dictionaries. It finds171 records with length/offset disagreements:94 length-only,73 length-and-offset, and4 offset-only. These are records, not171 independent root failures. No observed count, buffer-alternation or task-stage-order disagreement was reported. Later length/offset damage can follow earlier malformed lengths.

Adjacent headers have338 matches,25 mismatches and3 partial pairs. Partial means only one side of the relevant header observation exists; it is not automatically a mismatch.

| Sender | Receiver | Zero-based coach | TX header length | RX header length |
|---|---|---:|---:|---:|
| (4,5) | (3,5) | 2 | 9 | 24,605 |
| (2,2) | (3,2) | 2 | 13 | 21,768 |
| (5,0) | (4,0) | 2 | 14 | 11,584 |
| (3,0) | (4,0) | 3 | 12 | 63,246 |

The25 mismatches occur at coach2 or3, after the first two coaches on those same links had matching headers. This often coincides with first buffer reuse, but that association alone does not identify a buffer-state bug.

One particularly useful local sequence is sender `(4,5)` to receiver `(3,5)`:

1. Sender coach1 has length12/offset3 at header, row, value and completion stages.
2. Sender value-completion record has simulator prefix222,377; receiver coach1 value-completion has prefix222,928.
3. Receiver posts coach2 header (224,162) and records length24,605 (224,943).
4. Sender coach2 header-launch record, length9/offset1, has prefix225,120.

Taken with the per-PE stage order, this supports investigating residual prior-payload data or incorrect transfer termination before the next header. Simulator-print prefixes are diagnostic context; formatting is not globally atomic and these differences are not device performance measurements. The durable evidence remains the actual differing sent/received lengths and ordered local records.

## Source consequence and next isolation target

The RX state1 path immediately applies the received u16 length to its fabric-input DSD. There is no `length <= max_local_nnz_rows` guard at that point. It can therefore request thousands of elements after an impossible header, leading to continued waiting and potential unsafe memory behavior depending on transfer termination. A fail-fast length assertion would improve diagnosis and containment; it would not fix the prior framing loss.

The inherited transfer code uses a variable-length memory-source DSD with a fabric-output DSD declared extent1; RX uses a variable fabric length with a capacity-sized memory destination. Offsetted forwarding starts after a coach's local prefix has been consumed. These source facts, together with third-coach corruption, make repeated header/rows/values transfers with nonzero offsets the highest-value isolation target. The reviewed public documentation did not unambiguously establish all unequal-explicit-DSR length-selection behavior, so this review does **not** claim a proven extent fix.

A minimal follow-up would replay three or four known coaches across two PEs using the exact queues, explicit DSRs/UTs and alternating buffers, checking every header/row/value bit. Include both offset0 and nonzero forwarding offsets. An equal-extents operand version can be a separately declared hypothesis control. Keep source changes isolated and compare exact payloads; avoid combining a route change, length guard, DSR reassignment and arithmetic change in one purported fix.

All review work was local. Frozen sources and actual evidence were preserved; no new remote operation or algorithm change was performed by this reviewer.
