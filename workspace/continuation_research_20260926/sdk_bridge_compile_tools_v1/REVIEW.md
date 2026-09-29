# Independent SDK compile adapter review

**SUPERSEDED INITIAL REVIEW: do not use as launch clearance.** Root is changing
the source-set check and correcting the SDK-specific policy/fault-model join.
A fresh exact-hash review is required for that changed adapter. The observations
below refer only to the historical `e1bcbf...` target and are preserved.

**Decision: conditional GO for bounded compilation of the separately reviewed
candidate.** No blocking defect was found in the compiler parameters or the
adaptation of existing custody/process/guard code. No preparation, launch,
remote action, SDK/compiler execution, or candidate mutation was performed by
this review. The root's offline tests and completed candidate review remain
prerequisites.

Review target `adapter.py` SHA-256:
`e1bcbf8321ac68244ad6aba5a9203059e35b530c3b6f6ba5281e9479e15dbe2a`.

Generated remote-source SHA-256, evaluated in memory only:
`083767def67dbcd40042bd48a07472745417f8b95afe75c583e21d519f1f5a56`.

## Verified

- All four fixed dependency hashes passed. The ACK module imports the exact
  authenticated base control object. Adapted remote source passes Python syntax
  parsing. Reversing precisely the three documented substitutions recovers the
  base remote source byte-for-byte.
- The ten compiler parameters match the SDK layout's dimensions and capacities:
  3000 rows/columns, 40 by 25 PEs, 1380 nonzeros, 75 local columns, 120 local rows,
  local vector/output extent 3, and pad-row start 120. Echo/resource inspection
  receives the full parameter set. Fabric dimensions 47 by 27 and offsets 4,1
  remain unchanged.
- The remote candidate join requires SDK arm, exact small geometric params,
  and exact full compiler params. Candidate source bytes join the package pins.
  Local preparation binds the exact input archive hash and execution policy.
- Namespace is distinct from the active row-owned experiments, remains directly
  under `/home/ubuntu`, and must be fresh. Source inventory is closed; names are
  canonical safe paths; streamed regular-file members are bounded and
  authenticated before extraction. File creation is exclusive.
- Current instance, boot, key/host alias and SSH options are inherited. No retry
  loop is introduced. The fixed `launch-v1` capture prevents a second launch
  through the same prepared directory, and remote namespace freshness provides
  a second barrier. Read-only progress captures may repeat without relaunching.
- Existing no-conflicting-compute census and all-other-jobs-received guard
  checks remain in the pre-write bootstrap. The compiler remains one bounded
  invocation, two workers, zero requested runtimes. Receipt publication,
  retrieval closure and actual ACK remain separate. ACK verifies terminal
  processes and calls guard cancellation to keep shutdown unarmed.
- Launch reserves 1680 + 5820 seconds before 19:00 UTC, giving a strict latest
  local launch before 16:55 UTC. It does not shorten compiler/runtime bounds.
  The remote bootstrap independently requires its compile/publication margin;
  the command and supervisor also enforce their inherited bounds.

## Non-blocking hardening and scope limits

1. `validate_candidate` checks more than 1000 and fewer than 1200 source files,
   but does not explicitly require all names `matrix/pe_0000.csl` through
   `matrix/pe_0999.csl`, unlike the base controller. Source count alone cannot
   establish all-owner source coverage. Restore that inexpensive exact-set
   requirement before freezing if practical, or explicitly bind the completed
   candidate source review establishing it. The later all-owner ELF initializer
   audit remains mandatory either way.

2. A successful compile/ACK qualifies custody and static image memory only.
   The inherited stored-image count permits shared images and is deliberately
   not a 1000-owner initializer proof. The SDK-specific all-owner coordinate,
   data-bit and ownership replay must run locally before runtime admission.
   Static reserve is not a measured stack/full-solver fit guarantee.

3. Candidate identity is selected at preparation and frozen by its manifest and
   source hashes; this adapter does not itself select or externally pin a
   scientifically reviewed candidate. Likewise, it is not an adversarial
   tamper-evident trust root for a rewritten local preparation record. Preserve
   prepared artifacts and keep the external reviewed candidate/admission joins.

4. The full-window deadline check is admission budgeting, not a promise of
   successful runtime completion. Runtime authorization/admission is separate.
   If current sparse work has not been fully collected, audited and actually
   acknowledged, or the 16:55 cutoff is missed, do not launch this compile by
   weakening bounds or bypassing the adapter.

The reviewer inspected the adapter, plan, base control, bootstrap, remote
compiler and ACK code, plus relevant SDK layout parameter declarations and
resource/process helpers. A first inline read-only Python command had a local
PowerShell quoting error before Python started; a corrected read-only command
then verified the hashes and reversible substitutions. It created no package
or launch capture and performed no network action.
