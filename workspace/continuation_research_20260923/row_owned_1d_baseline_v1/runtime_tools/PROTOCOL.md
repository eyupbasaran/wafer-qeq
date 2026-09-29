# One saved-q55 product: accuracy-only runtime contract

The frozen 1D source is unchanged. One cold SDK session uses exactly one `start`, epoch 1, mode 0. The input is the exact q55 vector used in the matched 2D pair. No matrix words are uploaded; no compiler, retry, solver iteration, or shutdown is requested.

The eight complete gathered-vector samples are fixed at (x,y): (0,0), (39,0), (0,24), (39,24), (19,12), (20,12), (9,6), (30,18).

Before uploads, capture all PE statuses and the first 16 CSR value/index words plus all four row pointers. Require cold-zero status and exact initializer prefixes. Upload only input bits, `[1,0]` configuration, and output poison. Read back those three arrays before starting. After the single start, capture input, output, configuration, status, all six time words, PRECHECK/READY/DONE results on every PE; capture the same CSR prefixes; and read the eight complete global-vector samples. Preserve every widened raw transport array and its decoded array. This is 26 D2H calls (636,000 wire bytes) and three H2D calls (32,000 bytes), excluding framing.

Successful protocol checks cover all 3,000 output/input words, all 1,000 PE counters and collective results, all 1,000 CSR prefixes and row pointers, and exactly eight vector replicas. They do not establish complete runtime matrix persistence or correctness of unobserved gathered words. The independent represented-H32/q55 numerical audit uses the existing fixed screening budget and acceptance logic unchanged.

Each SDK call records host elapsed time for diagnosing orchestration cost. The root timestamp interval begins before READY broadcast and ends before DONE broadcast. It includes vector zero fill, gather, all 3,000-value finite checks on every PE, complete-row accumulation and local validation, and DONE reduction. It excludes PRECHECK and final DONE broadcast/callback. It is not matched to the 2D interval and supports no direct speedup claim.

Runtime preparation must first bind an actual successful 1D compile receipt and exact ACK, recheck all 1,000 ELFs, initializer words and the 1,024-byte static reserve. No compile receipt is assumed here. Prospective bounds: runtime 5,400 s; runner 5,580 s; outer 5,640 s; transport 5,880 s; overall 6,300 s. There is no extension or retry.
