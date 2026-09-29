# A2 activation trust design and implementation status

Date: 2026-07-26

## Decision

Validation and held-out evidence is not authorizable in the current repository.
There is no pinned external trust root, no independently issued activation
receipt, and no implemented signature verifier. A caller-created protocol,
`ActivationClosure`, and matching digest dictionary therefore cannot establish
evidence eligibility.

This is an intentional fail-closed boundary, not an unfinished receipt that may
be treated as valid. `authorize_a2_phase` currently returns an authorization
only for `development`; that object is structurally unable to represent a
confirmatory cohort or a true eligibility bit. Exact validation/held-out inputs
are checked and then terminate with `A2ActivationTrustUnavailable`.

## Synthetic test path

`validate_synthetic_a2_activation_fixture` is the only positive fixture path.
It accepts the bytes of every registered artifact, hashes those bytes inside the
activation module, checks the active protocol and closure, and returns
`SyntheticActivationValidation` with status `synthetic-structure-only`.

That result:

- is not an `A2Authorization`;
- always reports `confirmatory_eligible == False` and
  `evidence_eligible == False`;
- cannot open an evidence-bearing gate scope;
- exists only to test canonical structure and content-addressing behavior.

The legacy `actual_bindings: Mapping[str, str]` argument remains temporarily on
`authorize_a2_phase` so stale callers get useful drift diagnostics. Agreement
among those caller assertions never crosses the trust boundary.

## Development optimizer scope and oracle boundary

The current A2 development optimizer does not consume or produce an
evidence-bearing `A2GateScope`. It requires a separate private-token
`A2DevelopmentOptimizerScope` opened only from development authorization with
the exact singleton provenance label `(("cohort", "development"),)`. The scope
content-binds the exact workload, device profile, and protocol digest and is
explicitly evidence-ineligible. It cannot be serialized into confirmatory
authority, substituted across workloads or profiles, or promoted by changing
a local flag. Its exact provenance label is a local structural assertion; it
does not independently establish where dataset bytes originated.

The exhaustive tiny oracle now minimizes the full fixed-tree A2 selection
order: the five integer criteria `(E,B,L,H,R)` followed by canonical state
bytes. For a fixed tree, `H` and `R` are invariants. The dynamic-programming
frontier retains equal-total alternatives with distinct cumulative directed-
link-count vectors so the maximum-link criterion is solved exactly, and the
canonical byte path breaks remaining ties. This is a full objective oracle for
one fixed candidate tree, not an oracle for tree choice or general joint A2.

The development joint driver searches a declared deterministic tree
portfolio. Its certifier independently reruns every first unique fixed-tree
solve under the retained exhaustive options, compares full result hashes, and
replays the exact candidate sequence, prefix, cache chronology, strict
descent, and terminal reason. The terminal certificate claims only
`candidate-portfolio-local-optimum`. It explicitly does not claim optimality
over all legal trees or general joint optimality; a permanent 3-by-3
regression demonstrates a legal monotone shortest tree omitted by the fixed
portfolio.

Focused verification passes 28 joint-optimizer tests and 24 fixed-tree-oracle
tests; the independent broader oracle slice passes 39 tests, the broader
A2/fixed-tree family passes 214 tests, and a selected adversarial replay passes
16 tests with 27 deselected. These are local source-contract tests. They do
not change the activation decision, create an immutable baseline, or
authorize validation or held-out evidence.

## Required production receipt design

The future external receipt must be canonical ASCII JSON with a closed schema.
The proposed schema identifier is
`waferqeq.a2-external-activation-receipt`, version 1. Its signed, unsigned body
must include at least:

- receipt ID and issue time;
- protocol ID and exact protocol byte digest;
- activation-closure byte digest;
- stage (`validation` or `held-out`);
- the complete, canonically ordered artifact name/digest set;
- issuer key ID and signature algorithm identifier;
- for held-out activation, the parent validation receipt digest and the exact
  objective-transduction pass-receipt digest.

The signature must cover a domain-separated canonical encoding of the entire
unsigned body. The signature envelope must add only the signature bytes; it
must not permit unsigned metadata. Duplicate fields, unknown fields, Boolean
versions, non-canonical ordering, non-ASCII encodings, non-finite numbers, and
unrecognized algorithms must be rejected before cryptographic verification.

No public key, key ID, signature, algorithm implementation, or receipt is
presently claimed as trusted or verified. The constants
`PINNED_ACTIVATION_TRUST_ROOTS == ()` and
`CONFIRMATORY_AUTHORIZATION_IMPLEMENTED == False` make that status explicit.

## Trust-root and byte-resolution requirements

The trust root must be pinned in reviewed source or an equally immutable
distribution channel. It must not be accepted from a CLI argument, environment
variable, experiment manifest, activation closure, or receipt. Key rotation
must require a reviewed source change and an auditable overlap/revocation rule.

Production authorization must resolve each registered artifact from its
protocol-defined immutable location and hash the bytes read from that location.
It must not accept a caller-supplied digest map as evidence. Resolution must
also bind repository/tag/timestamp provenance and reject missing files,
symlinks or path escapes where relevant, read races, duplicate logical names,
and bytes that change between validation and execution.

## Staged activation rule

Receipt authority is monotone and stage-specific:

1. A validation receipt may authorize only the frozen validation cohort.
2. A held-out receipt is a different external decision. It must bind the
   accepted validation receipt and the preregistered transduction pass receipt.
3. Validation authority must never be promoted to held-out authority by a
   local status edit, a new closure, or a recomputed digest.
4. Neither receipt may authorize development artifacts or cohorts outside its
   exact signed scope.

## Implementation needed before activation

1. Obtain the real independent activation authority and public-key material.
2. Freeze and review the canonical receipt schema and signature domain.
3. Implement verification with a maintained cryptographic library and fixed
   known-answer/adversarial tests; do not implement ad-hoc cryptography.
4. Implement immutable artifact-byte resolution and race-safe execution
   handoff.
5. Add separate validation and held-out receipt loaders and stage checks.
6. Red-team key substitution, self-signed receipts, signature malleability,
   stage escalation, artifact substitution, path races, and replay.
7. Only then introduce a production authorization type that can represent
   evidence eligibility.

## Implemented `a2_gate_scope` migration

The migration is implemented as `open_synthetic_gate_scope_fixture`. It
consumes `SyntheticActivationValidation` and returns a permanently synthetic,
evidence-ineligible scope. Every gate reconstructs and rechecks scope
integrity, exact case membership, full method/control closure, factorial cells,
and evaluator membership before analysis.

Production `open_gate_scope` still calls fail-closed authorization and cannot
open validation or held-out evidence. Synthetic scope, gate, record, and
runner paths cannot be promoted by a local eligibility bit or matching digest.
The production path remains reserved for a future opaque externally verified
authorization type.

## Verified regressions

The activation-focused suite covers caller self-authorization, caller-authored
fake receipt bytes, mutated artifact bytes, direct authorization-value forgery,
inactive/status-flipped protocols, digest/name drift, protocol transplant,
canonical closure parsing, and explicit rejection of Boolean activation and
protocol versions.

On 2026-07-26, the integrated activation, scope, gate, record, budget, and
runner structural suites passed locally; the earlier focused
activation/budget/runner slice passed 65 tests and the gate-scope slice passed
18 tests. Focused Ruff also passed. The current development optimizer/oracle
counts and their narrower claim boundary are recorded above. These are
synthetic or development-only source-contract checks. See
[`A2_EVIDENCE_AND_RUNNER_RED_TEAM_2026-07-26.md`](A2_EVIDENCE_AND_RUNNER_RED_TEAM_2026-07-26.md)
for the remaining trusted-execution blockers.
