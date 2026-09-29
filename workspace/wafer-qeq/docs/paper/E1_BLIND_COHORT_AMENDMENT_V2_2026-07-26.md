# E1 blind-cohort prospective amendment v2

Date prepared: 2026-07-26

Status: **freeze candidate; not committed and not externally timestamped**

No NIST pulse was queried, no beacon root or other future seed was derived,
no cohort case was generated, and no solver, scheduler, or experiment result
was obtained while preparing this amendment.

Authoritative machine-readable candidate:
`docs/paper/e1-blind-cohort-amendment-v2.json`

Candidate SHA-256:
`de7451690f7ff9aa136c5152a066ca895e59aa141e889b9b3496fd83365a2bfe`

Protected parent preregistration SHA-256:
`67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf`

Protected v1 freeze-candidate SHA-256:
`e9d49d80b310c563f5d695b509ab175ee31a54b5b2476e62e96315e512dff0b3`

## Decision and exact scope

This is a visible prospective amendment, not an interpretation of v1. On
promotion, it supersedes only the future E1 group-split rule and the
confirmatory exact-completion floor. It retains:

- all 24 v1 group definitions and ten variants per group;
- the 12 intended-feasible and 12 intended-infeasible groups;
- the beacon target, output normalization, and root-seed formula;
- the v1 case generator, topology cap, encodings, and source closure; and
- whole-group integrity and the no-replacement/no-resampling policy.

The parent preregistration and v1 freeze-candidate bytes remain immutable
history. The conflict is explicit: the parent and v1 use one permutation of
all 24 groups, whereas v2 uses two feasibility-stratified permutations. This
amendment becomes effective only if it is committed, externally timestamped
before the beacon, and bound by the separate operational freeze described
below.

## Amended split

The intended-feasibility label is a fixed generator-design field already
present in the protected v1 group table; it is not a solver outcome and cannot
be recomputed after generation.

The algorithm is:

1. form the lexicographically ordered list of the 12 intended-feasible v1
   group IDs;
2. form the lexicographically ordered list of the 12 intended-infeasible v1
   group IDs;
3. independently Fisher-Yates shuffle those lists using the frozen v1
   SHA-256 counter RNG and separate seed domains `split-feasible-v2` and
   `split-infeasible-v2`;
4. assign the first four groups from each permutation to validation; and
5. assign the remaining eight groups from each permutation to blind.

The result is always 4 feasible plus 4 infeasible validation groups and
8 feasible plus 8 infeasible blind groups. Each group remains intact. There
is no rerandomization for mesh, fanout, congestion, payload, or resource
balance; their realized validation/blind distributions must be reported.

The module exposes only
`build_synthetic_test_split`, whose return value is marked
`synthetic-test-vector-only-not-cohort-evidence`. It accepts an already
supplied test digest and cannot derive a beacon root or generate a case.
There is deliberately no authoritative split or cohort-generation API in the
v2 module.

## Confirmatory exact-reference gate

The blind cohort contains exactly 80 intended-feasible cases in eight
independent generator groups. The confirmatory scheduler-quality gate passes
only if **all 80** complete:

- the minimum-epoch solve;
- the minimum-batch solve at that epoch count;
- canonicalization;
- zero numerical gap;
- exact integer-row replay; and
- independent schedule verification.

A cap, timeout, out-of-memory event, incomplete canonicalization, process
failure, or replay failure remains reportable evidence but fails the
confirmatory quality gate. It cannot reduce the denominator. There is no
imputation, replacement, resampling, cohort transfer, seed change, or
denominator relaxation. Generator group remains the primary sampling unit.

## Operational freeze blocks authority

The repository intentionally does not contain
`docs/paper/e1-operational-freeze-index-v1.json`. Therefore
`assert_operational_freezes_ready` currently fails closed.

The future index must itself be content-addressed by its caller, must bind the
exact v2 amendment, and must bind all of the following repository files by
path and SHA-256:

1. an exact-execution limits manifest;
2. the calibration evidence used to choose those limits;
3. a NIST dual-verifier evidence contract;
4. two separate NIST verifier source-closure manifests;
5. every source file and historical differential-test report in each
   verifier closure; and
6. the external timestamp receipt.

The index must declare a 40- or 64-hex commit and a freeze time no later than
`2026-08-09T23:59:59Z`. The receipt bytes are checked by content address.
Authenticating the timestamp authority and proving that the commit contains
the declared files remain mandatory release-audit steps; a local function
cannot establish those external facts.

Every JSON object is parsed with duplicate-key rejection at every nesting
depth. Every bound path must use its exact canonical POSIX relative spelling;
spellings containing `..`, `.`, repeated separators, trailing separators,
absolute roots, or backslashes are rejected. Content-address validation also
rejects symlink traversal and verifies that the strictly resolved regular file
remains inside the strictly resolved repository root. The real-symlink
adversarial test is conditional on host filesystem support; portable lexical
escape and simulated resolved-containment tests always run.

### Exact-execution limits

The limits manifest must pin numeric and semantic process limits, tool
versions, machine class, threads and parallel cases, solver determinism,
presolve and tolerances, per-query time and node limits, canonicalization
query count, total case wall time, hard memory, incumbent and horizon policy,
case order, exact-complete statuses, and crash/infrastructure handling.

It must content-address calibration evidence and state that calibration used
only development and synthetic fixtures, never validation or blind cases.
Adaptive retries, post-outcome cap changes, and denominator relaxation must
all be explicitly disabled. Numeric values are intentionally absent here:
they must be chosen from a documented pre-beacon pilot, not invented or tuned
against future outcomes.

### Independent NIST verification

The two verifier closures must have distinct verifier IDs and implementation
owners. Their source paths and source digests may not overlap, each must state
that it shares no validation core with the other, and each must bind a
historical differential-test report.

The separately frozen evidence contract must require raw candidate,
predecessor, successor, anchor, certificate, target/next/previous,
intervening-pulse, and HTTP-metadata artifacts. It must define chain
validation as recomputation of `outputValue`, certificate-bound signature
verification, certificate identity/validity checks, URI/chain/pulse/time
relations, predecessor linkage, and the accepted status mask. It must define
firstness from archived target/next/previous responses and every intervening
pulse.

It must also freeze the official HTTPS endpoints, API/schema version, exact
timestamp field and millisecond-to-UTC conversion, 128-lowercase-hex output
normalization, certificate policy, accepted status-code mask, selection
target, 24-hour unavailability boundary, and polling/outage/retry policy.

A future source-closed wrapper must run both implementations and require exact
agreement on candidate URI, output value, signature validity, chain validity,
timestamp, and firstness. A caller-supplied Boolean is not evidence. Missing
artifacts, schema drift, or verifier disagreement must block seed derivation,
splitting, and generation.

Passing the current operational-freeze readiness check is therefore necessary
but not sufficient for authority. The actual dual-verifier evidence wrapper
does not yet exist and must be independently frozen before an authoritative
split API can be added.

## Source closure

| Repository-relative file | SHA-256 |
| --- | --- |
| `src/waferqeq_compiler/e1_blind_cohort.py` | `fc274b4c31fb4444811e80b0d628a6ef8a885488fcfbf1c1686be0970f607fee` |
| `src/waferqeq_compiler/e1_blind_cohort_v2.py` | `84e42a163b46aecac158ad963792a2443ad6ace3b2c6f00029717237edd44d7b` |

## Promotion blockers

Before any pulse observation, seed derivation, split, or case generation:

1. choose exact limits using development/synthetic calibration only;
2. freeze the limits manifest and its calibration evidence;
3. implement and independently review two NIST verifiers;
4. freeze their disjoint source closures, historical tests, and shared
   evidence contract;
5. add the operational index that binds those artifacts and this amendment;
6. commit/tag the closed tree with the researcher's real Git identity;
7. obtain and independently audit an external timestamp; and
8. add a later source-closed dual-evidence wrapper that still fails closed on
   disagreement.

Until all eight steps are complete, the v2 artifact is a prospective design
candidate and no authoritative E1 cohort may be created.
