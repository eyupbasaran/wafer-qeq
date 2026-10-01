# Separate CONP/ME neutrality feasibility, version 1

## Authorization and complete bound

The user explicitly approved the question asking for a separate, local-only,
at-most-two-hour feasibility study of CONP/ME's double-precision neutrality
correction. Admission clock: 2026-10-01 23:05:14 UTC. Complete work, inspection
and evidence preservation by **2026-10-02 01:05:14 UTC** (04:05:14 Istanbul),
earlier than the overall 09:00 UTC research deadline. Two hours is a cap, not a
target to fill. Do not start work that cannot terminate and preserve evidence
inside this bound.

No VM, MD, simulator, native compiler, solver run, resource purchase/resize,
performance campaign or upstream write is authorized here. Reading pinned
public sources and small existing examples is allowed. No old evidence or
numerical threshold changes. No automatic second study or scope extension.

## Question and unchanged application threshold

At upstream commit `551b0a9c96a9fbd529795da3b2c82b4c7cbe103a`, determine whether
the `fabs(qsum_totalGA) < 5e-14` branch in `POST2ND_localGA_neutrality` can change
with the reduction of the same represented double-precision inputs, and what
that establishes about a real consumer. The literal threshold is the binary64
value obtained from `5e-14`, not an invented decimal-exact threshold. Equality
does not take the early-return path. The old FP32 `2^-24` contract is unrelated
and will not be ported silently.

## Ordered local work

1. Trace all active callers, the provenance of `qsum_totalGA`, default controls,
   the correction magnitude and downstream modified state in pinned source.
   In particular distinguish an already rounded sum from raw per-atom charges,
   and a total-system excess from an electrode-only sum.
2. Inspect upstream example inventory before choosing any small source data.
   Preserve chosen source identities and disclose whether data contain actual
   charges relevant to this branch. Do not manufacture application provenance.
3. If useful, run a small standard-library Python reduction reproducer, without
   importing our FP32 candidate. Decode binary64 raw words independently into
   exact integer/rational sums; compare the native-style serial diagnostic,
   selected tree orders and a practical accurate sum. Include strict-boundary,
   signed/zero and ordinary controls. Simulated reduction trees are not MPI
   implementation measurements, and finite synthetic vectors are not MD data.
4. Evaluate the strongest objection first: the threshold may intentionally
   suppress negligible corrections, while uncertainty from the solver/model
   dominates summation. Exact represented-input classification by itself does
   not prove a physical or practical benefit.

The local reproducer, if admitted, has a 60-second execution cap and small
bounded inputs. It is a numerical diagnostic, not a timing benchmark or
full-domain proof. Keep synthetic and upstream-example results separate.

### Source-driven diagnostic specification, before numerical execution

Source inspection at 23:10 UTC identified a second issue in scope: the PCG,
CG and inverse paths call `reset_nonzero()` after post-treatment; its loop
unconditionally adds `numeric_limits<double>::epsilon()` to every local
electrode charge. The comment about zero charges does not match a zero-only
test. The diagnostic will reproduce this single scalar operation on the
upstream example's stored and input-script-assigned charges. It will not claim
these are solved endpoint charges, nor emulate the solver/correction matrix.

Example selection is both pinned example data files below 500,000 bytes:
`examples/2nm_GRA/data.lammpsdata` and
`examples/GRA_nanochannel/data_small.lammpsdata`. The first input uses
`neutrality on`, the second `neutrality off`; both are retained regardless of
outcome. Charge assignments from the scripts and the first script's 3-by-3
replication are treated as explicitly derived input variants, not new data or
MD execution. No sampled timestep or production result is invented.

For each input variant, inspect all, electrolyte and electrode charges, using
file order, reverse, atom-id order and charge-sorted order. Simulate serial
within-rank sums plus balanced global trees for rank counts 1, 2, 4, 8 and 16,
with contiguous and round-robin partitions. These are counterfactual ordering
diagnostics, not observed MPI decompositions. All specified outcomes are kept.
Compare `math.fsum` only as an accurate diagnostic, not an exact-threshold
proof or a measured performance winner. Also report whether the epsilon
mutation changes the exact represented total. Synthetic zero, strict-threshold
neighbors and cancellation controls are included separately.

## Decision criteria

- **No-go:** no active relevant branch; no documented application need beyond
  mathematical boundary consistency; or only synthetic tiny differences with
  no defensible meaningful consequence. Preserve a scoped negative decision.
- **Lead only:** a genuine active consumer and reproducible reduction-sensitive
  branch exist, but physical relevance or cost is unproved. Do not call this a
  bug, physical failure, novel summation algorithm or publishable result.
- **Further study justified:** an independent consumer requirement plus a
  credible, source-grounded consequential mechanism is supported. This is not
  permission for MD/VM or a follow-on experiment; request any new authority.

Use one decision report with source identities and minimal runnable numerical
evidence. Avoid redundant audit layers. Publication quality remains unproved
unless a distinct, supported contribution actually emerges.
