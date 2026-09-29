# Offline union coverage of twenty saved QEq frames

All twenty complete water3000 frames 997–1016 were included, with both saved
frame-997 ownership permutations fixed before this experiment. The producer and
an independent saved-output auditor both passed. No native operator or new
numerical solve was executed.

The mapping owns three complete matrix rows per PE on a 40-by-25 grid. It is a
one-dimensional whole-row matrix partition on a two-dimensional PE grid. RCB
changes the permutation; the union changes which vector values are communicated.

| Quantity | Geometric RCB | Current random |
|---|---:|---:|
| Maximum actual three-row CSR nonzeros, over all 20 frames | 1,330 | 1,318 |
| Largest descriptor count per owner | 204 | 1,142 |
| Uniform complete metadata allocation, bytes/PE | 2,456 | 8,084 |
| One-RHS directed-link words per union exchange | 1,179,142 | 2,650,815 |
| One-RHS reduction against full distribution | 60.656% | 11.551% |
| Two-RHS directed-link words per union exchange | 2,335,165 | 5,277,630 |
| Two-RHS reduction against full distribution | 61.042% | 11.951% |
| Maximum one-RHS conditional memory proxy, bytes | 45,668 | 54,160 |
| One-RHS owners exceeding the 48,128-byte proxy limit | 0/1,000 | 1,000/1,000 |
| Maximum two-RHS conditional memory proxy, bytes | 50,384 | 61,736 |
| Two-RHS owners exceeding that limit | 976/1,000 | 1,000/1,000 |

Relative specifically to the same geometric mapping's frame-997 schedule, the
union exchanges about 1.20% more link words, while preserving roughly 61% lower
volume than full distribution. This is not the worst overhead relative to every
individual frame: only the stated frame-997 endpoint comparison is made here.
Unused compact slots are recorded per frame and owner; they are not substituted
for actual network traffic, which also includes transit values and headers.

## What was verified

For each mapping the independent auditor checked 25,194,984 coefficient terms
over the twenty frames, exact source-H64 to represented-H32 casts and coordinate
round trips, complete union equality (not only coverage), every compact address,
and 53,000 ordered descriptor groups. Both RHS traffic counts, complete uniform
metadata and all owner-level memory proxies were independently recomputed.

The CSR capacity is the maximum actual per-frame three-row nonzero count, not
the nonzeros of a union matrix. Matrix coefficients, column indices and row
pointers still change per frame. Native capacity admission and update mechanisms
for those changes have not been implemented or qualified.

## Interpretation

This is evidence that one static communication plan can represent this known
twenty-frame window at modest extra traffic. The window spans 9.5 fs of a single
previously used trajectory; it is not independent chemistry or a held-out test.
The plan uses knowledge of all twenty frames. It does not establish a method for
predicting future support online. An unknown frame outside the union must be
rejected or trigger a new validated plan.

The memory proxy retains an old linked-code base and a 4,096-byte unknown-code
allowance. It is not a newly linked integrated kernel. The separately sized
one-RHS estimate does not prove that the current MAX_RHS2 source fits. Static
validation reuse, safe epoch/buffer retirement and amortized speed are unmeasured.
Changing-vector finite checks cannot be removed based on this structural test.

## Evidence

- Prospective plan: `756f1123be31e07b1225620f8fa3af26db0271cbb158ee338edcbb297f32eca4`.
- Producer `result-v1/result.json`: `b4c1acc0d73042f00e6a62215dbd57008b0853faa306482a3b3e72e351fec4f9`; 35.922 seconds, complete 20-by-2 scope.
- Independent `saved-audit-v1.json`: `aeaf1b8d3d80221bd64a17753183fb24f23cb9a023a252ce7c06e0bf0e925689`; saved-only watchdog completed in 21.185 seconds.
- Both bounded operations terminated normally within their prospective 120-second limits. Timing here records local audit duration, not device performance.
