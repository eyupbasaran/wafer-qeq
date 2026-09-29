# Experiment 017 privacy and source-custody amendment v2

Date: 2026-07-28  
Status: prospective, outcome-free amendment; not an execution authorization

## Purpose

This amendment replaces the private, machine-specific Campaign-A
administrative dependency in the Experiment 017 follow-up protocol with a
canonical sanitized disclosure. It also defines complete Git-tree custody for
every functional input.

The amendment changes privacy and custody only. It does not select results,
change the registered scientific matrix, increase a cap, alter an endpoint, or
retroactively create an external preregistration.

## Preserved scientific commitments

The v2 chain must reproduce these nested plan authorities exactly:

| Plan | Cell count | SHA-256 |
| --- | ---: | --- |
| S restricted fixed-state mechanism | 1,120 | `7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3` |
| M masked main-versus-sham intervention | 1,120 | `fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251` |
| L legacy-only comparator | 560 | `1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab` |
| Matched sham-enabled counterpart | 560 | `e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00` |

The registered primary denominator remains 3,360 new cells: S, M, and L.
The matched sham-enabled counterpart is a bound pairing source for L and is
not an additional newly executed denominator.

The masked exact-gate identity remains
`4633429a7cc95250c46ddbd94eaa7b90895253b748027a6d152a869e5fcc8b5c`.

## Sanitized administrative disclosure

The prospective v2 protocol binds:

- path:
  `experiments/017_a2_critical_pair_development/campaign_a_administrative_custody_disclosure_v1.json`
- byte count: 6,012
- file SHA-256:
  `a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e`
- record SHA-256:
  `a2ffb33cecc1bee83629c34164f3753c537bec9c78488dcfd5dd42d57e861c86`
- schema:
  `waferqeq.experiment017-campaign-a-administrative-custody-disclosure`
- status:
  `sanitized-derived-disclosure-of-private-pre-freeze-administrative-history`

The disclosure preserves exact hashes and safe administrative facts from
three private lifecycle receipts while projecting thirteen identity-bearing
values to stable nonidentifying labels. The raw receipts and the eight prior
shards remain private and are not required for public v2 verification.

The disclosure establishes neither authenticity nor a scientific result. It
does not make the prior sentinel run uncontended, timing-eligible,
future-pair-eligible, or externally preregistered.

## Evidence-class correction

The statement that scientific outcome values were not inspected before the v1
protocol freeze is not present in the three lifecycle receipts and is not
proved by the sanitized disclosure. It was an operator declaration recorded
in the predecessor protocol.

V2 must carry it only as:

- value: `false`;
- evidence class:
  `inherited-operator-declaration-from-v1-protocol-not-proven-by-disclosure-or-lifecycle-receipts`;
- predecessor protocol file SHA-256:
  `709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203`;
- predecessor protocol-record SHA-256:
  `53056253217f70bc31e3141ab705bdaaafcac7ecefe96d549e3bf3458944b34e`.

No v2 report may describe that declaration as independently verified by the
administrative receipts.

## Prospective functional closure

The expected clean-replay union is:

| Closure | Expected files | Rule |
| --- | ---: | --- |
| Causal runner v2 | 66 | 65 historical roles, eight one-for-one v2 path replacements, plus the sanitized disclosure |
| Phase-3 v2 | 14 | seven tool/test role pairs |
| Sealed portfolio bundle | 5 | unchanged read-only bundle |
| Exact union | 85 | the three sets must be disjoint |

The 66 and 85 counts are hypotheses until the final outcome-free Linux
`plan` command derives the exact path set and byte authorities. If a verifier
imports or executes another source, that source is a functional dependency and
must increase the denominator.

The v2 protocol verifier must validate the fixed disclosure itself. It must
not open the private lifecycle receipts or prior outcome shards.

## Cycle-free Git custody

The source chain is:

```text
C0 root source commit -> C1 receipt-only commit -> C2 lightweight tag at C1
```

### C0

C0 is a root commit whose complete tree equals the approved source allowlist.
Every entry is a regular Git blob with the reviewed mode and exact live bytes.
The package receipt and external anchor are absent.

The required-closure manifest contains each functional member's path, byte
count, SHA-256, Git mode, role, and ordinal. Its authority is recomputed from
the canonical closure body without embedding the manifest's own file hash.

### C1

C1 has exactly one parent, C0. Its complete tree map is C0 plus only:

`experiments/017_a2_critical_pair_development/primary_sham_causal_execution_package_v2.json`

That receipt is one mode-`100644` blob. No C0 source object or mode changes.

The package may bind C0, but it cannot bind C1, its own file or Git-blob
identity, the future tag, or the external anchor without creating a cycle.

### C2

C2 is the lightweight tag:

`refs/tags/waferqeq-experiment017-causal-package-v2-<package-file-sha256>`

It points exactly to C1. The external-anchor receipt remains outside Git and
may bind C0, C1, the package, the canonical remote, and two identical remote
tag resolutions.

## Fail-closed privacy boundary

The complete private Campaign-A raw tree is:

- ignored by Git;
- a non-overridable prohibited prefix in the staging auditor;
- excluded from the source allowlist and required closures;
- absent from C0 and C1;
- unnecessary for clean v2 replay.

The v1 protocol, v1 verifier, v1 hardware closure plan, and path-bearing v1
documents remain historical private evidence. Their bytes are not rewritten,
and they are excluded from the minimal public v2 source tree.

## Required gates before any registered outcome

1. Retain and independently verify two byte-identical sanitized-disclosure
   candidates.
2. Generate protocol v2 and its independent receipt without raw Campaign-A
   reads.
3. Generate masked preflight v2, then run the v2 outcome-free plan twice.
4. Prove the four scientific plan authorities above are unchanged.
5. Generate compiler-cohort freeze v2 and prove its membership is unchanged.
6. Complete all fourteen Phase-3 v2 role files and adversarial tests.
7. Freeze the exact closure manifest, allowlist, and owner-approved policy.
8. Pass staging-auditor `prestage` and exact `index` modes.
9. Create C0 and repeat verification in a sterile Linux checkout.
10. Emit two byte-identical package candidates and retain one.
11. Pass `receipt-index`, create C1, and prove the one-file transition.
12. Push C1 and C2, resolve the tag twice, and retain the external anchor
    outside Git.
13. Pass the uncontended-host C3 preflight.

Until all applicable gates pass, no new registered causal outcome is
evidence-eligible.

## Nonclaims

This amendment does not establish:

- strict external preregistration;
- a chemistry result;
- compiler or Fabric Simulator execution;
- physical WSE-3 execution;
- performance, scaling, or energy efficiency;
- prior-run timing evidence;
- source licensing or release authorization.

