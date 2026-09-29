# WaferQEq G0 owner decision packet

Date prepared: 2026-07-26  
Status: **unsigned; G0 remains blocked**

This packet collects the owner decisions needed before the first immutable
WaferQEq baseline. It is an engineering release record, not a legal conclusion
or legal advice. An unchecked choice, placeholder, or missing reviewer keeps
G0 fail-closed.

Authoritative context:

- [machine-readable third-party inventory](../../THIRD_PARTY.json);
- [third-party and release review](THIRD_PARTY_AND_RELEASE_REVIEW.md);
- [G0 immutable-baseline checklist](../G0_IMMUTABLE_BASELINE_CHECKLIST.md);
- [acceptance critical path v4](../paper/ACCEPTANCE_CRITICAL_PATH_V4_2026-07-26.md);
- [source-closure audit](../paper/SOURCE_CLOSURE_AUDIT_2026-07-26.md); and
- [artifact index](../artifacts/ARTIFACT_INDEX_V1.md).

## Current facts; no owner decision required

- `main` is an unborn branch: it has no commit, tag, configured author, or
  remote.
- The sibling `../waferqeq-lammps-export` is an initialized `main` repository
  with no commit or remote. Its prepared 23-file source boundary includes the
  synthetic `tests/fixtures/two_atom.wqeq` fixture and excludes generated
  exports, evidence, chemistry payloads, binaries, and logs. Its portable
  ordinal path-plus-file-hash digest is
  `3de0e3849f22745000d538a376b2cecee98b81f406c22c9d13dee2f5290b53a7`.
- The root project license is unselected. `THIRD_PARTY.json` records exactly
  six open release blockers.
- **The Cerebras SDK four-neighbor stencil provenance is already closed.**
  It is bound to immutable SDK tag `v2.10.0`, commit
  `4866cf330333446cb5e529e10f36be4600d1df29`, exact upstream blobs and
  fragments, and the propagated local inventory. Its upstream license is
  Apache-2.0. This is source-provenance closure only; it is not project-wide
  release clearance.
- The vendored SDK allreduce source, LICENSE, and NOTICE are also byte-bound.
  Their attribution must remain intact.

## Required repository identity and destinations

These fields are required for G0. A URL below identifies a repository that the
owner has created or approved; filling this packet does not create one.

| Field | Owner-supplied value |
| --- | --- |
| Git author legal/display name | `[FILL]` |
| Git author email | `[FILL]` |
| Main repository canonical URL | `[FILL]` |
| Main repository visibility | `[FILL: public / private]` |
| Main remote name | `[FILL; recommended: origin]` |
| Exporter repository canonical URL | `[FILL]` |
| Exporter repository visibility | `[FILL: public / private]` |
| Exporter remote name | `[FILL; recommended: origin]` |
| Exporter baseline tag | `[FILL]` |
| Main baseline tag | `[FILL]` |
| Main/exporter tag mode | `[FILL: signed annotated / owner-approved annotated]` |
| Signing key ID, if signed | `[FILL or N/A]` |
| External timestamp provider and public verification URL | `[FILL]` |
| Credential handling | `Credentials remain outside Git: [CONFIRM yes/no]` |

Recommended conservative default: keep both repositories private until the
six decisions below, a clean-clone replay, and the staged inventories pass
review. The main project and GPL exporter remain separate repositories.

## Six required release decisions

### D1. License for original reviewed WaferQEq code

Select one:

- [ ] **Recommended engineering default:** Apache-2.0 for original, reviewed
      WaferQEq project code only.
- [ ] Another license: `[FILL SPDX expression and rationale]`.
- [ ] No external source release; keep private: `[FILL rationale]`.

Required record:

| Field | Decision |
| --- | --- |
| Selected project license/SPDX expression | `[FILL]` |
| Exact scope or reviewed path-policy digest | `[FILL]` |
| Root license path and post-review SHA-256 | `[FILL after creation/review]` |
| Excluded or separately governed classes | `[FILL; must address GPL exporter, reaxff_qeq.py, vendored SDK source, chemistry bytes, SDK outputs, and evidence]` |
| Project owner/institutional approver | `[FILL]` |
| Review date UTC and review record | `[FILL]` |

The Apache-2.0 recommendation does **not** apply automatically to GPL material,
vendored code, copied or translated material, chemistry data, compiler output,
or SDK evidence. It expresses no conclusion about those classes.

### D2. GPL-separated LAMMPS exporter closure

Select one:

- [ ] **Recommended conservative default:** retain a separate
      `GPL-2.0-only` repository; review the exact license bytes; track the
      synthetic fixture and source provenance; exclude exports, evidence,
      binaries, force fields, LAMMPS inputs, and generated datasets; then bind
      the first reviewed commit, tag, remote, and clean-clone test receipt.
- [ ] Keep the exporter private and unavailable: `[FILL rationale and replay
      substitute]`.
- [ ] Another reviewed boundary: `[FILL]`.

Required record:

| Field | Decision |
| --- | --- |
| Boundary choice | `[FILL]` |
| Reviewed exporter license expression | `[FILL]` |
| Reviewed LICENSE bytes/SHA-256 | `[FILL]` |
| `tests/fixtures/two_atom.wqeq` policy | `[FILL; recommended: track as synthetic test source]` |
| Machine-readable source-provenance policy | `[FILL; recommended: track reviewed metadata]` |
| Explicit release exclusions | `[FILL]` |
| First commit/tag and clean-clone receipt | `[GENERATED G0 EXIT EVIDENCE after owner signoff]` |
| Reviewer and date UTC | `[FILL]` |

The currently pinned upstream LAMMPS object is commit
`c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`, tree
`08c4aaeb98d6c8d2f8334d4eaeb5be12a0c14fc5`.

### D3. `reaxff_qeq.py` authorship and derivation

Answer every question for
[`src/waferqeq/reaxff_qeq.py`](../../src/waferqeq/reaxff_qeq.py):

1. Who authored or generated each material portion? `[FILL]`
2. When and in which repository/draft was it first written? `[FILL]`
3. Which LAMMPS files, line ranges, documentation, equations, papers, source
   snippets, prompts, or prior implementations were consulted? `[FILL]`
4. For each function, was the implementation independently re-derived,
   manually translated/transliterated, copied, adapted, or tool/LLM-generated?
   `[FILL function-to-method mapping]`
5. Were the eight taper expressions, Horner evaluation order, shielding/power
   expression, or the `14.4` constant transcribed from implementation source?
   `[FILL separately for each]`
6. What drafts, notes, prompts, generated outputs, or source records survive,
   and where are their content hashes recorded? `[FILL]`
7. Can every author confirm that all copied or translated implementation bytes
   have been identified above? `[FILL yes/no, names, date UTC]`
8. What distribution boundary did the reviewer approve? `[FILL]`

Required disposition:

- [ ] **Recommended conservative default:** withhold this file from the
      permissive source release, or place it in a separately reviewed
      GPL-governed component, until the record supports a different boundary.
- [ ] Reviewed as original project code: `[FILL evidence and reviewer]`.
- [ ] Other: `[FILL]`.

Reviewer/name: `[FILL]`  
Review date UTC and record: `[FILL]`

### D4. CHO105 redistribution

Select one:

- [ ] **Recommended conservative default:** keep all CHO105 payload bytes
      restricted and local; publish only reviewed, nonrestricted metadata plus
      a pinned acquisition/generation recipe.
- [ ] Redistribute only the explicitly approved classes below.
- [ ] No public replay material: `[FILL rationale and claim consequence]`.

Class-by-class decision:

| Artifact class | Public / restricted / omitted | Reviewer, basis, and record |
| --- | --- | --- |
| Sanitized metadata/manifest | `[FILL]` | `[FILL]` |
| `arrays.npz` chemistry payload | `[FILL]` | `[FILL]` |
| `source-evidence.npz` | `[FILL]` | `[FILL]` |
| Force field and QEq parameter bytes | `[FILL]` | `[FILL]` |
| Source input/frames/trajectory | `[FILL]` | `[FILL]` |
| Pinned acquisition/generation recipe | `[FILL]` | `[FILL]` |

Restricted storage identity and access policy: `[FILL]`  
Public replay recipe URL/digest, if any: `[FILL]`  
Decision owner/date UTC: `[FILL]`

### D5. Gate E SDK/EULA evidence handling

Recommended conservative default: keep the complete Gate E archive restricted.
Publish its reviewed digest/member inventory and a source-only replay/checker
path, not compiler-generated binaries, unless an explicit review permits each
artifact class.

Applicable EULA record:

| Field | Decision |
| --- | --- |
| Exact EULA filename/version/effective date | `[FILL]` |
| Exact bytes and SHA-256 | `[FILL]` |
| Contract/account context that makes it applicable | `[FILL]` |
| Reviewer and review date UTC | `[FILL]` |
| Full archive disposition | `[FILL; recommended: restricted]` |
| Restricted storage identity/access policy | `[FILL]` |
| Public replay substitute URL/digest | `[FILL]` |

Class-by-class decision:

| Artifact class | Public / restricted / regenerable-only | Review record |
| --- | --- | --- |
| Original project CSL/source | `[FILL]` | `[FILL]` |
| Apache SDK example source | `[FILL]` | `[FILL]` |
| Compiler-generated ELF | `[FILL]` | `[FILL]` |
| Compiler-generated JSON/resource trees | `[FILL]` | `[FILL]` |
| Fabric Simulator logs | `[FILL]` | `[FILL]` |
| NPZ result captures | `[FILL]` | `[FILL]` |

### D6. Existing mixed `dist` bundle

Select one:

- [ ] **Recommended conservative default:** permanently classify
      `dist/wafer-qeq-m4-v2-20260725.tar.gz` as
      `excluded-do-not-release`; do not upload, reuse, or relabel it. Build a
      new source-only package after D1--D5 and clean-clone review.
- [ ] Another disposition: `[FILL; requires explicit review of every embedded
      class]`.

Required record:

| Field | Decision |
| --- | --- |
| Existing bundle disposition | `[FILL]` |
| Local retention/access or approved destruction record | `[FILL]` |
| External locations checked for accidental upload | `[FILL]` |
| New source-only package policy | `[FILL]` |
| Reviewer and date UTC | `[FILL]` |

## Staffing fields

Person-day values are capacity commitments, not scientific deadlines. Fill the
accountable owner and available person-days before that lane starts. H0/H1 may
remain blank when physical access is not pursued; they do not block the
simulator-only paper.

| Lane | Planned range | Accountable owner | Available person-days and window |
| --- | ---: | --- | --- |
| G0 | 3--5 | `[FILL]` | `[FILL]` |
| B0 backend conformance | 8--12 | `[FILL]` | `[FILL]` |
| B1 simulator measurement | 3--5 | `[FILL]` | `[FILL]` |
| S0/S1 counted scaling | 10--15 | `[FILL]` | `[FILL]` |
| C0/C1 chemistry | 8--12 | `[FILL]` | `[FILL]` |
| E0/E1 exact reference | 8--15 plus solver envelope | `[FILL]` | `[FILL]` |
| D0a A2 development | 20--30 | `[FILL]` | `[FILL]` |
| D0b A2 validation freeze | 3--5 | `[FILL]` | `[FILL]` |
| T0 device transduction | 5--8 | `[FILL]` | `[FILL]` |
| A0 held-out A2 | 5--8 | `[FILL]` | `[FILL]` |
| P0 persistent QEq/SpMV | 12--20 | `[FILL]` | `[FILL]` |
| F0 paper/artifact | 10--15 | `[FILL]` | `[FILL]` |
| H0 access request, optional | 1--2 | `[FILL or N/A]` | `[FILL or N/A]` |
| H1 hardware, optional | 5--10 plus queue wait | `[FILL or N/A]` | `[FILL or N/A]` |

## Optional physical-access identity

This section is **not required for the simulator-only G0/F0 path**. It becomes
required before H0 submission or any physical WSE-3 request. Use the current
[ALCF submission template](../hardware/ALCF_DD_WAFERQEQ_SUBMISSION_TEMPLATE_2026-07-26.md);
do not reuse historical unconfirmed system-hour estimates.

| Field | Value |
| --- | --- |
| PI name/title | `[FILL or N/A]` |
| Institution/department/country | `[FILL or N/A]` |
| PI email | `[FILL or N/A]` |
| Technical contact/name/email | `[FILL or N/A]` |
| Facility/program/account | `[FILL or N/A]` |
| Institutional and open-science approver | `[FILL or N/A]` |
| Publication/security constraints | `[FILL or N/A]` |
| Facility-confirmed units, quantity, and period | `[FILL or N/A]` |

## Owner signoff

Signoff means the entries above are factual owner decisions. It does not by
itself clear G0: the decisions must be reflected in reviewed source metadata,
the two repository closures, tests, a clean Linux replay, and the external
receipt.

| Signoff | Name | Decision/date UTC |
| --- | --- | --- |
| Project owner | `[FILL]` | `[FILL: approve / reject; date]` |
| G0 accountable owner | `[FILL]` | `[FILL: accept lane; date]` |
| Release/provenance reviewer | `[FILL]` | `[FILL: approve / reject; date]` |
| Institutional/IP reviewer, if required | `[FILL or N/A]` | `[FILL]` |

Owner-decision-field audit performed by: `[FILL]`  
Owner-decision-field audit date UTC: `[FILL]`  
Unfilled owner-decision fields: `[FILL; must be NONE to begin closure]`

Fields explicitly labelled `GENERATED G0 EXIT EVIDENCE` are populated during
the authorized closure sequence. They are not owner choices, but G0 cannot
exit until they and the final closure review are complete.

## Commands reserved for after signoff

**Do not run any command in this section until all required fields are signed,
the corresponding license/metadata edits are reviewed, both remote
repositories already exist, and explicit tracked-file allowlists have been
approved.** These commands are recorded here for execution by the G0 owner;
they have not been run while preparing this packet.

Set each referenced environment variable from the signed values. Never use
literal placeholders, `git add .`, or `git add -f`. The exporter must be
closed first. Its exact commit, tag, remote, and closure digest must then be
entered into the main repository's factual inventory and independently
reviewed before the main repository is staged.

```bash
# Repository identity and pre-existing remote binding.
git config --local user.name "$G0_GIT_AUTHOR_NAME"
git config --local user.email "$G0_GIT_AUTHOR_EMAIL"
git remote add "$G0_MAIN_REMOTE_NAME" "$G0_MAIN_REMOTE_URL"

git -C ../waferqeq-lammps-export config --local user.name "$G0_GIT_AUTHOR_NAME"
git -C ../waferqeq-lammps-export config --local user.email "$G0_GIT_AUTHOR_EMAIL"
git -C ../waferqeq-lammps-export remote add   "$G0_EXPORTER_REMOTE_NAME" "$G0_EXPORTER_REMOTE_URL"

# Phase 1: close the exporter first. Its fixture must be tracked, not hidden
# by *.wqeq.
if git -C ../waferqeq-lammps-export check-ignore -q   tests/fixtures/two_atom.wqeq; then
  echo "ERROR: required synthetic fixture is still ignored" >&2
  exit 1
fi
(cd ../waferqeq-lammps-export && python3 -m unittest discover -s tests -v)

git -C ../waferqeq-lammps-export add   --pathspec-from-file="$G0_EXPORTER_TRACKED_ALLOWLIST"
git -C ../waferqeq-lammps-export diff --cached --check
git -C ../waferqeq-lammps-export diff --cached --name-status
git -C ../waferqeq-lammps-export diff --cached --stat

# Use -s instead of -a only when the signed packet selected a configured key.
git -C ../waferqeq-lammps-export commit -m "$G0_EXPORTER_COMMIT_MESSAGE"
git -C ../waferqeq-lammps-export tag -a "$G0_EXPORTER_TAG"   -m "$G0_EXPORTER_TAG_MESSAGE"

git -C ../waferqeq-lammps-export rev-parse HEAD^{commit}
git -C ../waferqeq-lammps-export rev-parse "$G0_EXPORTER_TAG^{tag}"
git -C ../waferqeq-lammps-export status --short

git push "$G0_EXPORTER_REMOTE_NAME" main
git push "$G0_EXPORTER_REMOTE_NAME" "refs/tags/$G0_EXPORTER_TAG"

# Generate the exporter closure twice outside both repositories.
python tools/build_git_source_closure.py   --repository ../waferqeq-lammps-export   --revision "$G0_EXPORTER_TAG" --tag "$G0_EXPORTER_TAG"   --output "$G0_EXPORTER_CLOSURE_A"
python tools/build_git_source_closure.py   --repository ../waferqeq-lammps-export   --revision "$G0_EXPORTER_TAG" --tag "$G0_EXPORTER_TAG"   --output "$G0_EXPORTER_CLOSURE_B"
cmp "$G0_EXPORTER_CLOSURE_A" "$G0_EXPORTER_CLOSURE_B"
sha256sum "$G0_EXPORTER_CLOSURE_A"
```

At this point, stop. Enter the exact exporter remote, commit, annotated tag
object, source-closure digest, fixture policy, and reviewed license bytes into
the main factual inventory. Obtain the release/provenance review over those
bytes. Only that reviewed state may enter Phase 2.

```bash
# Phase 2: review and close the main repository.
python -m pytest -q tests/test_third_party_inventory.py
python -m pytest -q
python -m ruff check .
git status --short
git status --ignored --short
git ls-files --cached --others --exclude-standard

# Stage only the owner-reviewed, one-path-per-line main allowlist.
git add --pathspec-from-file="$G0_MAIN_TRACKED_ALLOWLIST"
git diff --cached --check
git diff --cached --name-status
git diff --cached --stat

git commit -m "$G0_MAIN_COMMIT_MESSAGE"
git tag -a "$G0_TAG" -m "$G0_TAG_MESSAGE"

git rev-parse HEAD^{commit}
git rev-parse "$G0_TAG^{tag}"
git status --short

git push "$G0_MAIN_REMOTE_NAME" main
git push "$G0_MAIN_REMOTE_NAME" "refs/tags/$G0_TAG"

# Generate the main source closure twice outside the repository and require
# byte identity. The receipt must additionally bind the annotated tag object.
python tools/build_git_source_closure.py   --revision HEAD --tag "$G0_TAG" --output "$G0_CLOSURE_A"
python tools/build_git_source_closure.py   --revision HEAD --tag "$G0_TAG" --output "$G0_CLOSURE_B"
cmp "$G0_CLOSURE_A" "$G0_CLOSURE_B"
sha256sum "$G0_CLOSURE_A"
git rev-parse "$G0_TAG^{tag}"
git cat-file -p "$G0_TAG"
```

Finally, construct the separate receipt described by the
[artifact index](../artifacts/ARTIFACT_INDEX_V1.md), obtain the selected
independently verifiable timestamp, and reconstruct everything from a fresh
offline Ubuntu clone. No registered experiment is authorized merely because
the commands above succeed.
