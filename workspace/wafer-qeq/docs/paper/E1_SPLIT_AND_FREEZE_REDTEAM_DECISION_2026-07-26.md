# E1 split and operational-freeze red-team decision

Date: 2026-07-26

Scope: prospective protocol design only. No future beacon was queried, no root
seed was derived, and no cohort case or outcome was generated or inspected.
The frozen parent preregistration and current v1 freeze-candidate artifacts
were not edited.

## Decision

**Prospectively publish a numbered E1 v2 amendment before the beacon.**

The amendment should retain the 24 fixed groups, ten cases per group, all
12/12 feasibility-balanced group definitions, the beacon target, the root-seed
formula, whole-group integrity, generators, gates, and no-replacement policy.
It should change only the split mechanism:

1. lexicographically form the twelve intended-feasible group IDs and twelve
   intended-infeasible group IDs;
2. Fisher-Yates each list independently with domain-separated streams
   `split-feasible-v2` and `split-infeasible-v2`;
3. assign the first four groups from each permutation to validation; and
4. assign the remaining eight from each permutation to blind evaluation.

This guarantees four feasible plus four infeasible validation groups and eight
plus eight blind groups while keeping every group intact. It remains
beacon-randomized; it is not a post-beacon rebalance.

This differs from the parent's single Fisher-Yates permutation and therefore
must be a visible prospective amendment, not an in-place reinterpretation.
The current v1 artifacts should remain immutable as superseded history.

## Exact risk in the v1 unstratified split

Let `Y` be the number of intended-feasible groups in the sixteen blind groups.
With twelve feasible and twelve infeasible groups, and eight groups drawn
without replacement for validation,

`P(Y=y) = C(12, 12-y) C(12, y-4) / C(24, 8)`, for `y=4,...,12`.

The denominator is `C(24,8) = 735,471`.

| Feasible blind groups `Y` | Feasible blind cases | Exact allocation count | Probability |
| ---: | ---: | ---: | ---: |
| 4 | 40 | 495 | 0.067304% |
| 5 | 50 | 9,504 | 1.292233% |
| 6 | 60 | 60,984 | 8.291829% |
| 7 | 70 | 174,240 | 23.690941% |
| 8 | 80 | 245,025 | 33.315386% |
| 9 | 90 | 174,240 | 23.690941% |
| 10 | 100 | 60,984 | 8.291829% |
| 11 | 110 | 9,504 | 1.292233% |
| 12 | 120 | 495 | 0.067304% |

The mean is eight groups, variance is `32/23 = 1.391304`, and standard
deviation is about 1.180 groups. The important tail probabilities are:

- `P(Y < 8) = 33.342307%`;
- `P(Y <= 6) = 9.651366%`;
- `P(Y <= 5) = 1.359537%`; and
- `P(Y = 4) = 0.067304%`.

Thus the worst case is rare, but v1 has a one-in-three chance of delivering
fewer than eight independent feasible blind groups. Forty cases from four
groups are not equivalent to forty independent observations. With group as
the sampling unit, four clusters give very coarse estimates and unstable
cluster-bootstrap uncertainty. This is an avoidable acceptance risk, not
merely a cosmetic imbalance.

The proposed v2 removes this random denominator risk: the blind cohort always
contains eight feasible and eight infeasible groups, or 80 cases in each
class.

As a sensitivity check, the current design has 348 possible validation
subsets that simultaneously achieve 4/4 feasibility, two groups from every
mesh, 4/4 resource symmetry, and a 2/3/3 allocation for each three-level
factor. A fully constrained uniform draw is therefore possible. It is not the
recommendation: feasibility-stratified Fisher-Yates is the smallest auditable
change that fixes the primary truth-denominator risk without adding a
348-subset enumeration rule.

## Exact-reference denominator

The v2 amendment should strengthen the reference-completion gate. Because it
fixes eight feasible blind groups, the clean acceptance-grade rule is:

> All 80 intended-feasible blind cases must complete the three-stage exact
> reference and pass exact-row and independent schedule replay before the
> scheduler-quality claim passes.

Any capped, timed-out, out-of-memory, incomplete-canonicalization, or replay
failure remains reportable negative evidence but makes the confirmatory
quality gate incomplete. It must not silently reduce a conditional
denominator. If the project elects a less strict minimum, it must freeze both
a case floor and a group floor; a case-only floor can concentrate completed
references in a few easy groups.

## Per-case exact limits must be frozen before the beacon

**Yes. Numeric limits and execution semantics must be content-addressed before
any validation or blind reference outcome is seen.**

Reference completion is part of the analysis denominator. Unfrozen limits
permit outcome-dependent censoring: hard cases can be converted from capped
to included, or the reverse, after their stratum or preliminary behavior is
known. “Record every cap” is necessary but does not remove this bias.

The execution manifest must pin at least:

- SciPy, HiGHS, Python, model-builder, and verifier source/tool versions;
- machine class, thread count, solver random/determinism settings, and
  parallel-case policy;
- presolve, integrality tolerance, per-MILP-query time limit, and node limit;
- canonicalization feasibility-query limit;
- a total per-case process wall limit and hard memory limit, because the
  solver time limit applies separately to many canonicalization queries;
- incumbent and horizon construction;
- case order and whether resource limits are per case or shared;
- exactly which statuses constitute exact-complete;
- one-attempt/restart rules for solver caps, process crashes, and documented
  infrastructure failures; and
- the no-adaptive-retry, no-cap-change, and no-denominator-relaxation rule.

The numeric values should be selected now using only development cases and
synthetic stress fixtures. Arbitrary limits should not be invented in the
amendment without such a pilot. Once selected, the pilot record, execution
wrapper, manifest, and hashes should be committed and externally timestamped
before the public pulse.

## NIST chain and firstness verification must also be frozen

**Yes. A Boolean `chain_valid` or `first_chain_valid` assertion plus a report
hash is not independently auditable verification.**

NIST currently describes Beacon 2.0 as a beta, work-in-progress service. Its
official page says pulses are 512-bit, sequence-numbered, timestamped, signed,
and hash-linked; it exposes time, previous, next, chain/pulse, and certificate
API calls. [NIST Beacon 2.0 service and API](https://csrc.nist.gov/projects/interoperable-randomness-beacons/beacon-20)

The NIST reference states that `outputValue` hashes the other pulse fields and
that `previous` copies the preceding pulse's `outputValue`, forming the chain;
it also describes certificate-bound signature verification and status flags.
[Draft NISTIR 8213](https://nvlpubs.nist.gov/nistpubs/ir/2019/NIST.IR.8213-draft.pdf)

Before the beacon, freeze and source-close:

1. the exact official HTTPS endpoints, API/schema version, timestamp field,
   millisecond conversion, and `outputValue` normalization;
2. the definition of “chain-valid,” including recomputation of `outputValue`,
   signature verification against the pulse certificate, certificate-ID and
   validity policy, URI/chain/pulse/time relations, predecessor linkage, and
   the accepted `statusCode` mask;
3. the definition of “first,” using archived target/next/previous responses
   and all intervening pulses—not a caller-supplied Boolean;
4. raw response bytes, candidate and predecessor/successor pulse bytes,
   certificate bytes, an anchor pulse, HTTP metadata, and SHA-256 receipts;
5. a primary verifier and an independently implemented or independently
   pinned second verifier, with exact agreement on candidate URI,
   `outputValue`, signature, chain, timestamp, and firstness;
6. polling cadence, 404/outage handling, clock source, retry policy, and the
   already frozen 24-hour amendment boundary; and
7. fail-closed behavior: disagreement, an unrecognized status flag, API/schema
   drift, certificate failure, or missing firstness evidence prevents seed
   derivation and cohort generation.

Because the service is explicitly beta, endpoint/schema and certificate drift
are realistic protocol risks. Freezing the verification code and evidence
contract now is materially stronger than deciding what “chain-valid” meant
after the pulse appears.

## Required pre-beacon sequence

1. Publish the prospective v2 split amendment and mark v1 superseded, while
   retaining v1 bytes and hashes.
2. Calibrate exact limits only on development/synthetic fixtures.
3. Freeze the exact-run wrapper, numeric limits, completion predicate, and
   source closure.
4. Implement and differential-test two beacon verifiers on historical pulses;
   freeze accepted status semantics and evidence files.
5. Commit/tag all artifacts and obtain an external timestamp.
6. Only then observe the target pulse, verify it independently, derive the
   root, generate inputs, and perform the frozen split.

The strongest decision is therefore not to rely on v1's favorable expected
balance. It is to remove the avoidable one-third independent-group risk before
the beacon, while there is still no result-dependent information.
