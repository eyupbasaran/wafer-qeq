# Dense natural-arithmetic two-H result

26 September 2026. The one native simulator session terminated normally. All
6,000 output words match the independent separately rounded Neumaier oracle;
all 40,000 terminal status words match the protocol expectations. Complete
retrieval, no-fatal/known-termination checks, source/compiled-initializer binding,
independent timestamp arithmetic and exact receipt acknowledgement passed.

The matrix is the frozen 3,000-row frame-997 H32, with geometric 40x25 ownership
and three complete rows per PE. The two inputs are q55 then q48. This is a
complete operator experiment, not a QEq solve or physical-wafer measurement.

| Observation | Simulator cycles |
| --- | ---: |
| Common root bracket, cold setup and two H applications | 877,803 |
| Root local setup through first H entry | 89,050 |
| Root first H entry through second H entry | 394,442 |
| Root second H entry through final consensus | 394,515 |
| Root first-H distribution interval | 185,476 |
| Root first-H row evaluation interval | 192,991 |

Distribution and checked row evaluation are both substantial. The distribution
interval includes validation, resets, READY agreement and transport; it is not
network-only time. Row evaluation includes checked Neumaier arithmetic and
counters. The second H has the same observed local distribution/row intervals.
Do not add maxima taken from different PEs into an alleged observed total.

The common bracket starts before the initial BOOT root broadcast and ends
before the terminal DONE root broadcast. It excludes the initial BOOT reduction,
terminal broadcast delivery tail, host I/O and compilation. The two local H
intervals have different final-boundary details; keep the primary common bracket
for the paired comparison.

Host runtime was 2,200.03 seconds. The first final input read waited 1,817.22
seconds for device execution and that transfer. These durations are simulator
orchestration observations, not hardware performance. They warn that a full
57-H all-Neumaier solve is unlikely to fit today's remaining window; simple
H-count scaling is only a scheduling scenario, not a measured full-solve time.
Do not launch a long integrated solve without a defensible bounded-time margin.

All 1,000 compiled initializers were verified before launch. Runtime static
persistence checks cover fixed prefixes, not unread CSR/metadata tails. Full
dynamic numerical outputs and statuses were read. There is no dense/sparse
speedup claim until the sparse arm completes the same gates. This is one frame,
two prescribed vectors and one observation, not a publication-ready result.

Evidence is under `dense_natural_runtime_v1`:

- Runtime receipt SHA-256: `bd51e33100aa9ca60646f8a7a66b707bdc9551c01ca589981cfb4fd2f66c3b01`.
- `retrieval-v1/result.json` and its closed `retrieved` inventory.
- `numerical-audit-v1.json` and bounded `numerical-audit-capture-v1`.
- `acknowledgement-v1/result.json`: exact receipt acknowledged, no shutdown
  requested, shutdown deadline null, all guarded jobs received at that point.

The separately prepared sparse runtime was subsequently launched in its fresh
namespace. Its result is pending. Older compiles, sources and failed attempts
remain preserved.
