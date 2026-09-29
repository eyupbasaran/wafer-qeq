# Independent row-owned native timing audit

**The actual correctness and timing gate passed.** Eleven synthetic audit-test groups passed first; the completed capture was then audited once without invoking the driver validator, compiler, SDK or solver.

| Epoch | Work | Root-clock cycles |
|---|---|---:|
| 1 | Row-interface wrapper-only | 4,278 |
| 2 | Input transpose and native SpMV, s | 34,564 |
| 3 | Input transpose and native SpMV, t | 34,564 |
| 4 | Input transpose and native SpMV, s | 34,564 |
| 5 | Input transpose and native SpMV, t | 34,564 |
| 6 | Row-interface wrapper-only | 4,278 |

These are simulator PE `(7,7)` release-to-completion-gather intervals. Root start was 2,969 each call; numerical end was 37,533 and wrapper-only end was 7,247. All other PE timestamp arrays were zero. The interval includes outer reset, message-passing initialization, INIT, two input-transpose phases and their completion collectives, collective-dispatch overhead, native initialization/transport/arithmetic/row scratch, and DONE gather. It excludes host movement and final acknowledgment. Mode zero includes reset/MP initialization/INIT, with no native multiplication or input transpose.

## Correctness and interface

All **768 numerical output values** passed the unchanged independent exact-dyadic `gamma_34` error bound. Maximum absolute errors were `1.7475268220046303e-5` for s and `1.2684154753417332e-5` for t; maximum error/bound ratios were `0.0804363` and `0.0513900`. Both repeated RHS pairs were bit-identical. Every numerical array also matched its previously qualified uninstrumented row-scratch output bit-for-bit.

The audit reconstructed canonical row ownership directly from global row IDs and input bits. Row input before/after remained exact. For each numerical call, all 56 remote packets carried the correct epoch/source tag and three unchanged FP32 words; eight diagonal triplets were copied locally. The native-input buffer had the required transposed ownership, and output remained canonical row-owned. Both phases reported 28 sends, 28 receives and zero errors on every PE. INIT, local/diagonal counters, callbacks, complete wrapper/body status and mode-zero poison all passed. No native-layout input was uploaded by the host. This comparison uses a resident matrix with the same input/output vector interface as the custom control; matrix preprocessing and initial distribution remain outside both intervals.

The complete ordered protocol contained **121 raw records, 92,096 32-bit staging words, 149 SDK-operation receipts and 306 orchestration-stage markers**. Matrix echoes passed before and after all calls; all native16 upper staging bits happened to be zero, while acceptance correctly compared their low16 bits. There were no partial records, SDK stop errors, unexpected output files or repeated-call differences.

## Custody and resources

- Package: 126,622 bytes; SHA-256 `f62a53391d4c540c811d54df3e4f660298c588c3434e5f2f42c124081dec7e79`. All 18 payload files, including the exact 13-file reviewed source closure, matched.
- All 250 retrieved files and 6,874,579 bounded-return bytes reconciled with the archive and preserved inventory. There were no omitted-file entries.
- Exactly one compile and one simulator session succeeded, with no timeout, forced kill, trace/log threshold breach, monitoring/termination error or surviving owned descendant in the captured gates. Compile/runtime host durations were 31.681/105.836 seconds; these are orchestration times.
- Trace file count and bytes were zero. The recorded prelaunch memory/disk headroom gates passed; they do not measure peak use.
- The final tree had 81 ELF files: 78 pre-runtime images (64 compute and 14 I/O/support), plus `generated/coord.elf`, `generated/default.elf` and `generated/MEMCPY_XY_ROUTES.elf`. All were independently parsed. Compute static low-memory ends ranged from 24,624 to 26,320 bytes; the maximum across all images was 35,952 bytes. This is static section evidence, not stack high-water measurement or a physical-device fit guarantee.

## Comparison and limits

The qualified custom scalar control takes 164,859 cycles on its first numerical call and 161,770 on its remaining three. Its cost divided by this paid-transpose native cost is **4.770** and **4.680**, respectively. Thus input redistribution does not remove the current native implementation's advantage on this fixed interface and matrix. This is adverse evidence for a speed advantage of the current custom backend.

The resident native-layout control takes 27,490 cycles. The new complete interval is 7,074 cycles larger, but this difference includes initialization, collectives, dispatcher/code-layout effects and transpose work across separately compiled arms. It is **not** an isolated transpose measurement. Wrapper-only subtraction would not establish a pure SpMV time either.

The two scalar implementations have different arithmetic orders and their accepted source-derived rounding bounds; no post-hoc tolerance was added. Results concern one 192-row principal submatrix of the exact water3000 matrix on 64 simulated PEs, with three rows owned per PE. They do not establish full-water or complete-QEq/PCG performance, general scaling, physical hardware performance, chemical accuracy, stock-SDK equivalence or research novelty. No confidence interval or broad speedup claim follows from these four fixed calls.

Actual result: `evidence/result.json`, SHA-256 `c26d00b7c79b98c781b65ad297d382484ae6eabef6e9872cb176cefdc4fc1bd2`. Auditor: `f4e1947e69ed66ee58839f74faaa92cddceec47d0864484797f18c55f24d15bc`. Comparison reports: custom `cf9a31776a2aa18878b0a036ec4f0db3ab94823d30c8cbfaf6e582b9d700814f`; resident native `4a0ba607107dea6d1f49175e7e90ce059ee075b1548bf6cc5604c934e2bda2d5`.
