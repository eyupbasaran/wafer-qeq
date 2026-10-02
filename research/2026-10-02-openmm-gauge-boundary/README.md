# OpenMM stopping contracts and gauge sensitivity

This checkpoint supports a reproducible Reference-platform stopping-contract
failure and a bounded causal diagnosis. It is the current lead for a numerical
software-verification case study, not proof of publication readiness, a new CG
algorithm, production chemistry impact or a Cerebras speedup.

## Start here

1. [Technical note](evidence/openmm_followup_synthesis_20261002_v1/TECHNICAL_NOTE.md)
   states the contract, mechanism, experiments and limitations.
2. [Claim decision](CLAIM_DECISION.md) separates demonstrated results from the
   missing research contribution.
3. [Turkish Pro review prompt](evidence/openmm_followup_synthesis_20261002_v1/PRO_REVIEW_TR.md)
   and [review checklist](evidence/openmm_followup_synthesis_20261002_v1/REVIEW_CHECKLIST.md)
   ask for a critical assessment, not an assumed positive verdict.
4. [Small public API reproducer](evidence/openmm_warm_pair_artifact_20261002_v1/README.md)
   needs an existing Python and OpenMM 8.6.1 environment, not a compiler or the
   large raw archive. Its minimal ZIP is only **7,657 bytes**.

## Findings

Across 504 distinct saved static response endpoints, the unchanged native
Reference PME derivative gives 460 passes and 44 violations of the default
`1e-4 kJ/mol/e` projected potential RMS tolerance, with no borderline result.
An independent exact-integer aggregation of all 10,543,104 saved binary64
gradient components agrees with every classification. This validates arithmetic
over the computed gradient words, not exact electrostatics or the native
gradient implementation itself. Counts are a designed test population, not a
failure-rate estimate.

At two previously unexecuted sizes, 18,432 and 20,000 particles, a registered
source-derived boundary predicted all 12 method/size/repetition classifications.
The 20,000-particle warm PCG pair returns the identical complete charge words at
two target potentials that cannot both satisfy the tolerance. Three process
repetitions agree; they are not three independent physical fixtures. The 30
boundary endpoints are separate from the 504 native-readback endpoints.

A common 10 V target shift also exposes warm unpreconditioned CG violations for
both bias signs. Disabling preconditioning is therefore not a general remedy
for these tested configurations. Three of four source-order replays pass the
frozen numerical correspondence gate. The fourth remains unqualified. An exact
decomposition of its rounded projection and four isolated one-step alpha
counterfactuals support a common-mode contamination diagnosis; neither is an
official solver trace or a qualified production fix.

The previous causal native patch and 68 selected upstream static calls remain
separate evidence. The blocked water-response experiment produced **zero of
288 planned endpoints**. No MD was run and neither application-control block
was bypassed. See the [reconciled counts](evidence/openmm_followup_synthesis_20261002_v1/EVIDENCE_SUMMARY.json)
and [exact-word audit](EXACT_GRADIENT_WORD_AUDIT.json).

## Complete evidence and small readable subset

The private [gauge and boundary Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-gauge-boundary-20261002-v1)
contains the complete new twelve-study archive and the small reproducer ZIP.
Release availability and server digests are confirmed only by a separate
publication receipt; this source snapshot precedes that receipt.

| Artifact | Scope |
|---|---|
| `openmm-warm-pair-minimal-v1.zip` | Six small review and reproducer files plus manifest; no large raw arrays |
| `openmm-gauge-boundary-complete-v1.zip` | Every regular file in twelve named studies, including raw arrays, binaries, blocked attempts, malformed readback and recovered evidence |
| [Readable manifest](READABLE_MANIFEST.json) | Explicitly selected small Git files; not all raw evidence |
| [Complete manifest](MANIFEST.json) | All 6,359 original logical paths, byte counts and SHA256 values |
| [Archive receipt](ARCHIVE_RECEIPT.json) | Locally verified 190,259,302-byte content-addressed ZIP |
| [Restoration audit](RESTORATION_AUDIT.json) | All 6,359 restored files hashed; exact aggregation, 10 unit tests and the restored public API reproducer passed |

The complete ZIP SHA256 is
`d6deec458dad1f83959ec00405f030c1eb495156192f1dd0f2145b0c8647ffc2`.
The minimal ZIP SHA256 is
`558218eff71f1071a545452405de29c7417eabd44bf1ab4c4fd37404624ab2d1`.
Use [restore.py](restore.py) to verify the complete archive and optionally
materialize its original directory layout into a new destination:

```text
python -B restore.py openmm-gauge-boundary-complete-v1.zip --destination restored-new
```

Restoration does not execute evidence. The same-host restored Python reproducer
then produced the identical full output under the already installed official
wheel. No restored native executable, new OS, fresh environment installation or
external replication was used.

This is an additive archive. The [earlier stopping-contract Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-stopping-contract-20261002-v1)
preserves the discovery, original causal patch and eight earlier studies. The
[native static Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/conp-native-static-20261002-v1)
preserves prior source/toolchain/wheel dependencies. They are not duplicated or
deleted. OS files, host Python and caches outside the named study directories
are not claimed as bundled dependencies.

## Publication boundary

The strongest supported output is a reproducible software defect case study
with a prospective size prediction, exact one-sided witnesses and a limited
causal intervention. Independent reproduction, maintainer assessment,
production-platform repair qualification and application-level materiality are
still absent. A full research-paper contribution remains to be established.
The [upstream issue draft](evidence/openmm_followup_synthesis_20261002_v1/UPSTREAM_ISSUE_DRAFT.md)
has **not** been submitted. This private checkpoint does not authorize public
contact, new MD, a VM restart, spending or work after the current deadline.
