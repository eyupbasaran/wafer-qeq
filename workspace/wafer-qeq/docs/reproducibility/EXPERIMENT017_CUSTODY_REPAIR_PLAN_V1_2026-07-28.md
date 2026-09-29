# Experiment 017 pre-outcome custody repair plan v1

Date: 2026-07-28  
Status: prospective, outcome-free repair plan; not an execution or publication authorization

## Purpose

This plan closes the remaining gap between a locally verified Experiment 017
implementation and a source commit that can honestly support the C1 package
and C2 external-anchor gates. It does not authorize a causal run, select a
license, disclose private evidence, or choose a public repository.

## Current evidence

- The current two-generation source matrix has 2,280 merged cases: 2,247
  passes, 33 explicit skips, and zero failures or errors.
- No registered causal outcome has been executed.
- The causal runner binds 65 files with authority
  `77565c58f541f9c3d0b21bc84bbaaee4aabd1736bad536d674fb70dd7d108496`.
- The Phase-3 package/anchor layer binds 14 disjoint files with authority
  `32189023f32834d24119f49b6191cb27047bacd05e5ce252ebcc102edc31f2d3`.
- A clean replay additionally reads five sealed portfolio-bundle files and
  three Campaign-A lifecycle receipts. The exact functional closure is
  therefore 87 files and 9,175,585 bytes. Its sorted path-list SHA-256 is
  `85467fa76db08006c81af38e0c6dcad0f1ba3862f672f86c429cf7cd9bc1c60c`.

## Gaps that must close before C1 or C2

### R1: disclosure-safe clean replay

The three required Campaign-A lifecycle receipts, the frozen protocol
verifier, and its builder contain an absolute Windows user-profile path and
host-runtime details. The receipts contain no registered scientific outcome
values, but publishing them can disclose owner identity. Omitting them breaks
the current clean-replay contract.

Resolution: prospectively replace the path-bearing custody dependency with a
canonical sanitized disclosure, update the verifier and builder, and refreeze
every downstream byte/hash authority before any causal outcome. If this
repair is not selected, the owner must explicitly accept the disclosure.

### R2: complete Git-tree custody

The current C2 verifier authenticates `HEAD`, the purpose-bound remote tag,
tracked cleanliness, and the exact committed package receipt. It does not
enumerate all 87 functional inputs and prove that each is a regular blob in
`HEAD` whose bytes equal the live file. Untracked inputs can therefore escape
the existing tracked-cleanliness check.

Resolution: add a canonical required-closure manifest and make both the
package and C2 verifier bind it. C2 must perform an exact `ls-tree` and
`cat-file` check for every member and reject a missing, duplicate, wrong-mode,
wrong-object, wrong-byte, or untracked-only member.

The privacy-v2 refreeze is expected to remove the three private lifecycle
receipts, add one sanitized disclosure inside a refrozen 66-file runner
closure, and preserve the 14-file Phase-3 plus five-file sealed-bundle sets.
That suggests an 85-file functional union, but neither 66 nor 85 is an
authority until the v2 outcome-free `plan` derives and verifies the exact
set. The manifest must include each member's Git mode and a cycle-free
authority recomputed from its canonical closure body.

### R3: reviewed staging boundary

The repository has no `HEAD`, author identity, remote, root license, or
owner-approved release scope. A broad stage is forbidden. The staging set
must be a strict reviewed allowlist with exact path classification and
byte-preserving Git attributes.

Resolution: use a read-only fail-closed auditor before staging and again
against the index. It must prove path syntax, filesystem containment,
non-ignored status, regular-file mode, exact classification, closure
coverage, raw-to-Git-blob byte identity, and deterministic reporting. The
auditor does not select a license or establish legal clearance.

### R4: sterile package census

The diagnostic package candidate scanned 294 JSON files, including 108
ignored files. A minimal clean checkout has only 14 JSON inputs before the
package receipt, so that candidate is not reproducible from the intended
source commit.

Resolution: do not retain the diagnostic candidate. Emit two byte-identical
candidates only from a sterile checkout of the exact source commit, then
retain the receipt by exclusive creation and carry those bytes into the
receipt-only commit.

### R5: portable execution environment

The outcome-free package is currently bound to a Windows CPython 3.11.7
scientific environment. The public Linux dependency lock is a separate
source-validation environment and must not be presented as a reproduction of
that runtime.

Resolution: preferably refreeze the pre-outcome package and preflight on the
approved Linux simulator host using an exact hash-checked environment. A
Windows-only lock is an acceptable archival fallback, but it does not close
the simulator-to-hardware portability objective.

## Ordered repair

1. Implement and exhaustively test the read-only allowlist auditor.
2. Create the 87-member required-closure authority and classify every intended
   release-support file separately.
3. Prospectively sanitize and refreeze the Campaign-A custody dependency.
4. Strengthen the package and external-anchor verifiers so every required
   member must exist byte-for-byte in `HEAD`.
5. Rerun the full source matrix and all custody/adversarial tests.
6. Obtain owner decisions for Git identity, public versus private custody,
   project license, and exact release scope.
7. Audit and stage only the approved allowlist, inspect the entire index, and
   create the initial source commit.
8. Revalidate in a sterile Linux checkout; emit the package twice and retain
   the byte-identical receipt.
9. Commit only that receipt, push the exact commit and purpose-bound tag, and
   retain the external-anchor receipt outside the anchored commit.
10. Require C1, C2, and an uncontended-host C3 preflight before the first
    registered causal cell.

## Gate criteria

| Gate | Required evidence |
| --- | --- |
| G0-A | Allowlist auditor passes prestage and exact-index modes |
| G0-B | No required file is ignored, untracked-only, transformed, or omitted |
| G0-C | Disclosure scan has no absolute owner path, credential, or private payload |
| G0-D | Root license and release-boundary notice are owner approved |
| C1 | Two sterile candidate emissions are byte-identical and one receipt is retained |
| C2 | Every required blob, package receipt, `HEAD`, remote tag, and end reread verifies |
| C3 | Exact Linux environment, host identity, no competing workload, and zero prior outcomes |
| E | All 3,360 registered cells complete with denominators, failures, and caps retained |
| F | Paired Fabric Simulator correctness/performance campaign passes its frozen gates |
| H | Physical WSE-3 replication or an explicitly limited simulator-only claim is documented |

Until G0-A through C3 pass, no causal outcome is evidence-eligible.
