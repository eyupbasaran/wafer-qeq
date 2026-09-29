# E1 blind-cohort generator and split freeze candidate

Date prepared: 2026-07-26

Status: **freeze candidate; not committed and not externally timestamped**

This artifact fills in the generator and split details intentionally left open
by the frozen A1.2/E1 preregistration. It does not amend or edit that
preregistration. No real beacon pulse has been selected, no future root seed
has been derived, and no authoritative cohort has been generated.

Authoritative machine-readable candidate:
`docs/paper/e1-blind-cohort-freeze-candidate-v1.json`

Candidate SHA-256:
`e9d49d80b310c563f5d695b509ab175ee31a54b5b2476e62e96315e512dff0b3`

Protected preregistration SHA-256:
`67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf`

## What is frozen by this candidate

The design contains exactly 24 generator groups and ten cases per group.
Every group has one level of each factor:

| Factor | Group quotas |
| --- | --- |
| Mesh | 2x2: 6; 3x2: 6; 3x3: 6; 4x3: 6 |
| Fanout | 1: 8; 2: 8; 3+: 8 |
| Congestion | low: 8; medium: 8; high: 8 |
| Payload | unit: 8; bimodal: 8; heterogeneous: 8 |
| Resource capacity | symmetric: 12; asymmetric: 12 |
| Intended feasibility | feasible: 12; infeasible: 12 |

The twelve infeasible groups exactly halve every other factor. Thus
feasibility is not confounded with mesh, fanout, congestion, payload, or
resource symmetry in the full input cohort. Nonunit infeasible groups have a
direct payload-over-capacity witness. Unit-payload infeasible groups have a
direct mandatory-residency-overflow witness. Every intended-feasible case is
feasible by a serial construction: payloads fit, resident capacity covers all
values, tree edges are adjacent, and at least one send and receive resource is
available.

This is a synthetic fixed-tree truth cohort. It contains no chemistry-derived
groups. Consequently, the preregistered whole-system/trajectory rule is
vacuously satisfied; adding chemistry-derived groups would require a numbered
amendment, not an in-place edit.

## Operational factor definitions

The generator uses three, four, and five values for low, medium, and high
congestion. Low cases accept only a realized directed-tree-edge peak load at
most two. Medium cases force three trees through one directed trunk and accept
a realized peak of three or four. High cases force all five trees through one
directed trunk and require a realized peak of exactly five.

Fanout is the exact number of non-source terminals for every value: one, two,
or three. Unit payloads are all one word. Bimodal payloads are a case-seed
rotation of `(1, 4)`. Heterogeneous payloads are a rotation of
`(1, 2, 3, 5)`. The generator records and content-addresses the resulting
workload, deterministic fixed tree set, and abstract profile, but no solver or
scheduler outcome.

Topology construction has a frozen 4,096-attempt cap. Exhausting it fails the
entire cohort. A case is never skipped, replaced, or resampled.

## Seed and split isolation

The root formula remains exactly:

`SHA256("WaferQEq-E1-blind-v1|" || normalized_beacon_output)`

The NIST `outputValue` representation is fixed as 128 lowercase hexadecimal
digits. A separate future retriever must establish that the pulse is
chain-valid and is the first chain-valid pulse at or after
`2026-08-10T00:00:00Z`. The generator accepts the pulse only with
content-addressed raw-pulse and chain-validation reports. A pulse more than 24
hours after the target is rejected and requires the preregistered amendment.

Randomness uses a versioned SHA-256 counter stream with unbiased rejection
sampling. Split, group, case, topology-attempt, and payload streams have
separate domains. Case generation is therefore independent of generation
order. Fisher-Yates permutes the lexicographically ordered group IDs; the
first eight whole groups are validation and the remaining sixteen are blind.
The split is not rerun to improve realized balance.

## Denominator and failure semantics

With twelve feasible and twelve infeasible groups, any selection of eight
validation groups leaves at least four feasible groups in the sixteen blind
groups. The blind set therefore has a hard lower bound of 40
feasible-by-construction cases.

The quality denominator is narrower: a blind, intended-feasible case must
complete all three reference stages—minimum epochs, minimum batches at that
epoch count, and canonicalization—with zero numerical gap, exact integer-row
replay, and independent schedule verification. At least 40 such cases are
required.

If fewer than 40 cases are exact-complete, the confirmatory result is
inconclusive and the gate fails. There is no imputation, replacement,
resampling, cohort transfer, seed change, or denominator relaxation. Every
timeout, memory failure, capped solve, incomplete canonicalization, generator
failure, heuristic failure, and verification failure remains in the record.
A heuristic failure is never an infeasibility proof.

HiGHS zero-gap conclusions plus exact feasible-witness replay are numerical
exact-reference evidence. They are not described as independently checkable
proofs that no better solution exists.

## Content-addressed output contract

Future case files have the form:

`cases/{case_id}.{canonical_case_record_sha256}.json`

The future cohort manifest has the form:

`manifest.{canonical_manifest_record_sha256}.json`

Records use sorted-key compact ASCII JSON with one trailing line feed.
Absolute paths, hostnames, process IDs, timestamps incidental to execution,
elapsed time, solver outcomes, and scheduler outcomes are excluded from case
input records. Split assignments and every case/group digest are bound in the
cohort manifest.

The authoritative API fails before generation unless it is given:

1. the exact spec file, whose source closure validates;
2. a 40- or 64-hex commit ID;
3. an external timestamp-receipt SHA-256; and
4. valid first-pulse and chain-validation evidence.

These fields make the required evidence explicit; the API does not itself
prove that a Git commit contains the files or that the external receipt is
authentic. Those remain release-process checks.

## Source closure

| Repository-relative file | SHA-256 |
| --- | --- |
| `src/waferqeq_compiler/e1_blind_cohort.py` | `fc274b4c31fb4444811e80b0d628a6ef8a885488fcfbf1c1686be0970f607fee` |
| `src/waferqeq_compiler/ir.py` | `6aea6cc120137d1ef5442360501c1c4dc53850d9a2a20c5b36491b5b50e3b4b9` |
| `src/waferqeq_compiler/search_audit.py` | `13f467b056620a2c0054e484db92a62cdcb7f8eb4e8e4c39044cdef7402a2dfa` |

The source closure is checked when the spec is loaded for authoritative
generation. Any source change requires a new candidate digest and review.

## Promotion checklist

Before this candidate becomes a real freeze:

1. review the 12/12 feasibility balance and the 40-case minimum;
2. choose and record the exact per-case solver process limits in the E1
   execution manifest before reference outcomes are inspected;
3. commit the candidate, implementation, documentation, and tests with the
   researcher's real Git identity;
4. obtain and retain an external immutable timestamp before the target pulse;
5. assign an owner and independent checker for NIST chain/firstness
   validation; and
6. run focused tests, the full suite, and Ruff against the committed tree.

The first, second, and fifth items require scientific or project-owner
confirmation. Until they are resolved and the commit is externally
timestamped, the accurate status is **freeze candidate**, not frozen protocol.
