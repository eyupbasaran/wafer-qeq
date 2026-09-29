# Experiment 017 custody owner packet v1

Date: 2026-07-28  
Status: owner decision required; no package receipt, external anchor, or causal
outcome is authorized by this packet

## Decision

The local scientific source gate is ready, but a broad `git add -A`, public
push, or package mint is not authorized. The next transition needs an explicit
owner decision on identity, repository visibility, licensing, and the exact
file allowlist.

The current external-anchor verifier accepts only an exact,
credential-free URL of the form:

```text
https://github.com/OWNER/REPOSITORY.git
```

It resolves the purpose-bound lightweight tag from a sterile directory with
interactive authentication and global/system Git configuration disabled.
Consequently, the production C2 path is effectively a **public GitHub
anchor**. A private local or GitHub commit can establish internal custody, but
it cannot satisfy the current C2 verifier.

This is a pre-outcome choice:

1. approve a public source-custody repository now and keep the current C2
   protocol;
2. keep the work private and prospectively amend, retest, rebind, and refreeze
   the external-anchor policy before minting or executing any causal outcome;
   or
3. defer the causal campaign until public release is acceptable.

Do not silently use credentials, an SSH URL, a mutable branch, a private tag,
or a different provider. Those would not satisfy the frozen verifier.

## Owner inputs

The following values and decisions are required:

| Input | Required form |
| --- | --- |
| Git author name | real individual, team, or organization identity authorized to own the commit |
| Git author email | authorized address or verified GitHub no-reply address |
| Canonical repository URL | exact `https://github.com/OWNER/REPOSITORY.git` |
| Visibility decision | public now, prospective private-anchor amendment, or defer |
| Project license | explicit root license and scope, or explicit all-rights-reserved/private-custody disposition |
| Evidence scope | approved inclusion/exclusion classes listed below |
| Historical-source scope | explicit permission to publish recovered predecessor blobs and their recovery receipt |

No identity should be invented, and no license should be selected by the
automation.

## Local commit audit

The audit completed before this packet found:

- no private-key, cloud-key, token, credential-bearing URL, signed-URL,
  `Authorization` header, sensitive filename, reparse-point, case-collision,
  or GitHub-size problem in the prospective tree;
- a noncanonical diagnostic Campaign A directory containing eight partial
  outcome shards, now excluded without deleting or rewriting it;
- ten CRLF/mixed files that `core.autocrlf=true` would have changed while
  staging, including five files already named by exact SHA-256 authorities;
- no root project license and an explicit `release_state: blocked` in
  `THIRD_PARTY.json`; and
- unresolved exporter, `reaxff_qeq.py`, CHO105, SDK/EULA, embedded evidence,
  retained log, generated report, post-run correction, and historical-blob
  publication decisions.

The byte hazard is closed by repository-wide `* -text` in `.gitattributes`.
An exhaustive filtered-versus-raw `git hash-object` audit then found zero byte
differences. `.gitignore` now excludes the noncanonical diagnostic campaign
and common private-key, environment, cloud credential, client secret,
keystore, and package-registry credential filenames.

These controls make a reviewed allowlist possible; they do not make a broad
stage or public release safe by themselves.

## Evidence classes requiring disposition

The owner-reviewed path allowlist must classify at least:

1. current compiler, runner, verifier, campaign, aggregate, and test source;
2. frozen protocol, preflight, source manifests, and outcome-free receipts;
3. `evidence/**` and experiment-local evidence, including retained logs;
4. CHO105 metadata separately from restricted trajectory/parameter payloads;
5. Cerebras SDK-derived or EULA-governed source, binaries, logs, and reports;
6. LAMMPS exporter closure and `src/waferqeq/reaxff_qeq.py` authorship;
7. generated HTML reports and noncanonical preclosure drafts;
8. `post_run_corrections/**`;
9. six recovered historical source blobs plus the optimizer reconstruction
   receipt; and
10. the future package receipt, while keeping the external-anchor receipt
    outside the anchored commit as required by the hash-cycle policy.

The exact 65-file causal runner closure, 14-file Phase-3 policy closure,
protocol, independent receipts, and their transitive non-code inputs must all
be present in the anchored source commit. A package containing hashes of
uncommitted local source is not adequate source custody.

## Required staging protocol

After the owner decisions:

1. generate an exact repository-relative allowlist, one reviewed regular file
   per entry;
2. reject ignored paths, symlinks, special files, duplicates, nonexistent
   paths, and any path outside the repository;
3. stage only through `git add --pathspec-from-file=<reviewed-file>`; never
   use `git add .`, `git add -A`, or `git add -f`;
4. compare every staged Git blob with the working-tree bytes and require zero
   transformations;
5. inspect the complete cached file list, sizes, modes, and diff before the
   first commit;
6. create the source-custody commit and rerun the complete two-generation
   source matrix from that exact tree;
7. while the causal-outcome census is still zero, emit the package candidate
   twice, require byte identity, and retain it by exclusive binary creation at
   the fixed receipt path;
8. commit the exact package receipt, require a clean tracked worktree, push
   that exact commit, and push the purpose-bound lightweight tag derived from
   the package-file SHA-256;
9. only after the remote tag resolves twice, retain the separately ignored
   external-anchor candidate and verify both the anchor and package; and
10. execute no causal cell until C2 and the uncontended-machine C3 preflight
    both pass.

The package and anchor files must never be created with a shell redirection
whose encoding or newline behavior is platform-dependent.

## Submission anonymity

The latest official SC policy permits dissemination such as technical reports
while requiring the paper itself to remain double-anonymous. The latest
complete IPDPS call also uses double-anonymous review and recommends preventive
measures to reduce accidental identity disclosure around public preprints.
The 2027 calls may differ and must be rechecked.

A public source anchor is therefore not automatically disqualifying, but it is
a real deanonymization risk. If the public path is selected, use a legitimate
team or organization repository, do not link identity-revealing material from
a double-anonymous manuscript unless the applicable call permits it, and
review author names, emails, acknowledgements, repository metadata, logs, and
generated reports before publication.

Official policy proxies checked on 2026-07-28:

- <https://sc26.supercomputing.org/program/papers/>
- <https://www.ipdps.org/ipdps2026/2026-call-for-papers.html>
- <https://www.ipdps.org/ipdps2026/2026-reproducibility-initiative.html>

## Current gate state

| Gate | State |
| --- | --- |
| C0 source readiness | pass locally: 2,280 merged cases, 2,247 passes, 33 explicit skips, zero failures/errors |
| Git byte-preservation and secret scan | pass locally |
| Owner-reviewed source allowlist | absent |
| Root license/release disposition | unresolved |
| Git identity, `HEAD`, and canonical remote | absent |
| C1 retained package | absent |
| C2 externally verified public anchor | absent |
| Causal outcomes | zero and unauthorized |

