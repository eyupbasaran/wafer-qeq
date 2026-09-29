# Transfer granularity: host-only tradeoff screen

26 September 2026. Six prospective granularities were screened on the unchanged
3,000-row frame-997 matrix and geometric 40-by-25 ownership. The bounded process
terminated successfully after 14.59 host seconds. No compiler, SDK session,
solver trajectory or scientific timing measurement was executed.

| Words per aligned block | Total link words per H, including headers | Copy descriptors across PEs | Largest compact vector | Maximum change in declared variable arrays per PE |
| ---: | ---: | ---: | ---: | ---: |
| 1, current candidate | 1,165,210 | 139,830 | 681 words | 0 B |
| 3, one owner block | 1,349,690 | 96,109 | 819 words | +280 B |
| 6 | 1,625,345 | 73,204 | 1,044 words | +1,080 B |
| 12 | 1,962,359 | 60,399 | 1,440 words | +2,786 B |
| 30 | 2,348,015 | 49,707 | 2,040 words | +5,344 B |
| 120, full source band | 2,909,075 | 44,073 | 3,000 words | +9,520 B |

The unit case reproduces every retained descriptor, mask, outgoing count and
compact rank. Each case preserves all 1,259,670 matrix references. Fresh
cumulative-demand reconstruction agrees with coarsening the existing forwarding
masks; all 24,000 directed vertical receiver demands have reciprocal ordered
sender demands. Six small transformation checks also pass. This verifies the
structural construction, not native scheduling, liveness, cycles or compiled fit.

The three-word case cuts descriptor count by 31.27%, while increasing total link
words by 15.83%, local copy words by 19.63%, and total compact storage words by
22.84%. It transfers all three entries of a source PE whenever any is needed.
These are owner blocks, not guaranteed water-molecule groups.

All six retain 23,075 vertical headers. Grouping changes nonempty packet lengths,
not which packets are empty. The current unit case's 1,165,210 count includes
23,075 headers: payload alone is 1,142,135 words. The dense exact-gather payload
reference is 2,997,000 words per H.

The last column covers only the changed compact buffer, validity bitmap and
uniform descriptor array. It is a maximum over same-owner declared-array
differences, not a prediction of linked-image maximum, dynamic stack or solver
fit. No runtime check was removed. Per-word store validation and the fixed
mask scans remain, so fewer descriptors may still be slower.

## Decision

Keep the active dense/sparse word-level comparison unchanged. Three-word
grouping is a conditional follow-on if measured distribution/packing cost makes
it plausible; it is not promoted to a native candidate yet. Grouping transfers
is an established optimization technique, with no novelty claim here.

Evidence: `result-v1/result.json`, `result-v1/intent.json`, and
`capture-v1/result.json`. All are preserved. The screen does not claim numerical
solver improvement, a native speedup, or publication readiness.
