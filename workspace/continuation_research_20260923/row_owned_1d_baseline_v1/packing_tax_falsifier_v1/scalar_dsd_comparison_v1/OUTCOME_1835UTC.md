# Checked descriptor packing: complete negative aggregate result

23 September 2026. This records a completed simulator microkernel comparison,
not a whole-operator or solver benchmark. Earlier source, results and notes remain
unchanged.

## Decision

Stop speed-first promotion of this checked descriptor implementation. It reduces
the measured processing intervals in all 14 prospectively fixed cases, but the sum
of processing, metadata/entry validation and reset intervals increases in all 14.
No case is omitted. The additional descriptor validation at the beginning of each
case outweighs the processing saving.

| Mapping | Fixed owners, each at RHS widths 1 and 2 | Processing ratio, scalar/DSD | Increase in measured segment sum |
|---|---|---:|---:|
| Geometric RCB | 430, 235, 254, 223 | 3.13–3.87 | 10.76–14.63% |
| Current random | 574, 807, 760 | 1.77–1.99 | 26.42–31.87% |

The sum is not elapsed runtime: gaps between clock pairs, completion tails,
host transfers, network transport and solver work are excluded. The independent
raw-clock replay is recorded separately when available. Canonical native and raw
word/clock audits passed for all 14 cases and 350 entry calls before comparison.

Both implementations reset for 168,365 measured cycles in each case. DSD adds
roughly 579k–815k cycles to begin metadata validation; later entry validation
differs by only 24 cycles per case. These are observations of this implementation,
not an inherent lower bound on descriptor packing.

The compute ELF's low-address allocation end rises from 27,584 to 34,928 bytes:
7,344 bytes including 5,112 bytes of descriptor arrays, 2,220 bytes of text,
4 bytes of data and 8 bytes of padding. See STATIC_MEMORY.md. The fixture's
uniform capacity of 834 descriptors is not a capacity claim for every owner:
the separately audited random mapping requires up to 1,141 on frame 997.

## What this means for the next experiment

Static topology validation could potentially be reused across vector operations,
but that is a different lifecycle contract and has not been measured here.
Changing-input finite checks, exactly-once/epoch validity and safe buffer reuse
cannot be discarded because metadata is static. The 20-frame union study checks
offline representability of a known window only. It does not prove online support
prediction or amortized speed.

A future matched experiment should separate setup from changing-vector execution
in both implementations, disclose the fault-detection assumptions, and measure
complete operator and accepted-solve costs. Do not retrospectively subtract the
metadata intervals from this result or label the processing-only ratio a solver
speedup. Do not reject all sparse halos from this one checked implementation.

## Evidence

- DSD native receipt: `35bbf877747c618c2603e74f8f874e3794d954846770bbf190a31340d28f0c47`; all 427 files retrieved, exact receipt acknowledged, shutdown countdown cancelled.
- DSD final `../../packing-tax-dsd-final-audit-v1/result.json`: `fa79610888877c1b1200fb73e84c1dfab0e19a1a8c0388bcbafb002ebddda7f0`.
- Scalar final `../../packing-tax-final-audit-v2/result.json`: `2666390be80587f2a9317eb4c0aafc36c6c26b62b3d967e7e2ccb70f0670bea8`.
- Matched all-14 comparison `result-v1.json`: `ef9dcaad949c14141673268de844447bfa42e57a316951168a9eb438b59f6ea0`.
- The DSD simulator session terminated normally after 1,508.828 seconds, with an explicit null fatal field. Wall time is execution custody, not a device-performance comparison with the scalar session.

No integrated speedup, scientific product, production memory fit, physical WSE
execution or publication-ready result is established by this experiment.

## Independent clock replay completed

`../independent_clock_audit_v1/result-v1.json` passed with SHA-256
`ea43d3fa2dc6d740ff6aab4464e3834ef2c12a62fa8cfcaffa8e1e9ce49d75a6`.
It independently decoded all 700 entries across both arms (21,000 raw u32 clock
words), joined the clock archives to the exact receipts, and reproduced all
14 processing wins and zero measured-segment-sum wins. The excluded between-pair
gaps total 4,935 scalar and 4,960 DSD cycles per case. Adding those particular
gaps does not reverse the negative result; pre-first/post-last work and gaps
between entry calls remain unmeasured.
