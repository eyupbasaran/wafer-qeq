# Experiment 017 causal Phase-3 readiness checkpoint v2

Date: 2026-07-27  
Status: outcome-free source checkpoint; not a package receipt, external anchor,
scientific result, simulator result, or hardware result

## Decision

The causal S/M/L campaign source is locally complete and tested. It is not yet
authorized to execute because the retained package receipt and its external
GitHub anchor are absent.

The current causal closure is deliberately bound to the local Windows runtime.
Therefore:

- run the 3,360 abstract causal cells on the exact frozen Windows environment;
- use Ubuntu/EC2 later for CSL compilation and Fabric Simulator work; and
- do not copy the current causal package to Ubuntu and describe it as the same
  frozen execution. A Linux causal run requires a prospective amendment, a new
  Linux dry-plan/environment closure, new tests, a new package receipt, and a
  new external anchor before its first outcome.

This separation avoids silently changing the numerical solver environment
while preserving Linux as the correct backend qualification platform.

## Current live evidence

| Item | Current evidence | Disposition |
| --- | --- | --- |
| Frozen protocol | File SHA-256 `709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203`; inner protocol SHA-256 `53056253217f70bc31e3141ab705bdaaafcac7ecefe96d549e3bf3458944b34e` | frozen |
| Dry plan | SHA-256 `c273ea5a71263b8fb6469dfa2588ee6491356751c625b0f325936eaf6be88182`; reproduced byte-identically in two outcome-free invocations (14,237 bytes each) | frozen |
| Runner source closure | 65 files; SHA-256 `77565c58f541f9c3d0b21bc84bbaaee4aabd1736bad536d674fb70dd7d108496` | frozen |
| Runtime environment | Windows 10 AMD64; CPython 3.11.7; NumPy 2.4.4; SciPy 1.17.1; HiGHS 1.12.0; environment SHA-256 `9ca93f4f89ef34db44ecfb505946368c8921160235fcc9d0bf3cec84dce96fa2` | frozen |
| Phase-3 policy closure | 14 ordered files; current source-binding SHA-256 `32189023f32834d24119f49b6191cb27047bacd05e5ce252ebcc102edc31f2d3` | source-complete |
| Focused root validation | 154 tests passed in 13.06 seconds with deterministic environment variables and plugin autoload disabled | passed locally |
| Repository validation | current successor lane: 2,181 passes and 32 Windows capability/manual skips; detached historical lane: 66 passes and one Windows symlink skip; merged JUnit contract: 2,280 cases, 2,247 passes, zero failures/errors, 33 skips | passed locally as a two-generation matrix |
| Outcome census | In-memory package emission found zero causal outcome filenames and zero causal shard schemas | outcome-free |
| Retained package receipt | `primary_sham_causal_execution_package_v1.json` | absent |
| External anchor receipt | `primary_sham_causal_execution_package_external_anchor_v1.json` | absent |
| Git custody | no `HEAD`, author name, author email, remote, root license, or reviewed staging allowlist; 773 nonignored files (22,229,103 bytes) are untracked; Git-filter byte audit has zero mismatches | blocked on owner decisions |

The current in-memory package candidate observed after the final provenance
and source gate has record SHA-256
`5a8652a4ba793e57db1037950af8261288250a27e3300a5cc01354ff61d8a49e`.
Two emissions were byte-identical. Its bounded census scanned 294 JSON files
and found zero matching causal outcome filenames and zero causal shard
schemas. The runner closure remains 65 files at
`77565c58f541f9c3d0b21bc84bbaaee4aabd1736bad536d674fb70dd7d108496`;
the Phase-3 binding remains 14 files at
`32189023f32834d24119f49b6191cb27047bacd05e5ce252ebcc102edc31f2d3`.
This candidate supersedes and revokes diagnostic candidates `b238f4...` and
`52d15c...`. It is neither retained nor authenticated and is not C1 evidence.

Correction note (2026-07-27): an earlier revision of this checkpoint
transcribed the dry-plan digest as `c273cc...`. The executable verifier, its
65-file runner closure, and two fresh byte-stable plan invocations all bind
`c273ea5a71263b8fb6469dfa2588ee6491356751c625b0f325936eaf6be88182`.
No protocol, source, outcome, or retained receipt was changed by this
documentation correction.

All earlier 12-file package identities and the intermediate 14-file identity
computed before the aggregate/certifier integration are revoked.

## Repository-wide source-provenance disposition

The earlier repository-wide failures were not random code regressions. Four
historical authorities expected predecessor bytes at two shared module paths,
while Experiment 017 intentionally binds hardened successor bytes at those
same paths. The predecessor bytes were recovered exactly and are stored as
extensionless content-addressed blobs. Historical replay now runs only in a
fresh detached overlay; the live Experiment 017 tree remains unchanged.

The verified entrypoint is:

```text
python -I tools/run_source_test_matrix.py
```

The current lane contains zero historical path-bound nodes. The historical
lane verifies five authority files, six test-file bindings, the two archived
predecessor blobs, and the two live successor blobs before materializing and
running. The complete historical lane passed 66 tests; its sole skip is the
Windows symlink-capability test.

Recovery update (2026-07-28): the two older rectilinear production receipts
now have byte-level custody for all six changed historical source blobs. The
final `src/waferqeq_compiler/a2_joint_optimizer.py` object is 75,424 bytes with
SHA-256
`ec01a2a4c7d6d1f8bca05fd39c5e2ec4c65712cea624c983baa71c206d8af8bc`.
It was reconstructed exactly from a verified base and 16 ordered successful
source-patch calls; the canonical recovery receipt binds the complete session
logs by digest, basename, call ID, and line number. The object remains
extensionless and outside importable trees. It is not a third override in the
existing two-file historical-test overlay, and no detached rectilinear replay
is claimed. The recovery authenticates neither a historical timestamp nor a
contemporaneous commit, does not alter the prospective causal source, and does
not authorize an outcome.

## Exact prospective denominator

| Design | Cells | Grouping |
| --- | ---: | --- |
| S restricted fixed-state mechanism | 1,120 | 280 complete four-state quartets |
| M masked main-versus-sham intervention | 1,120 | 560 pairs, 280 arm/condition quartets, 140 capacity contrasts |
| L legacy-only augmentation | 560 | 560 same-closure pairs |
| L matched new sham-enabled counterpart | 560 | paired one-to-one with L |
| Total new cells | 3,360 | no sentinel-selected or replacement cells |

## Executable scientific gates

S passes only when:

- G1 has 280 complete and estimand-ready quartets and zero partial quartets;
- G2 has exactly 1,120 independently validated analytical certificates and
  280 fully certified quartets;
- G3 matches all 1,120 per-cell predictions and all 280 interaction/theorem
  predictions; and
- G4 reproduces the exact registered nuisance strata and denominators,
  including the actual two path-turn strata.

M passes only when:

- G8 has all 560 exact route-identity pairs, 280 complete arm/condition
  quartets, and 140 complete capacity contrasts; and
- G9 has all of those units estimand-ready and matching the frozen endpoint,
  condition, and capacity-modulation policies.

L passes only when:

- G5 has 560 newly executed same-closure pairs and uses no prior Campaign A
  shard;
- G6 has all 560 pairs estimand-ready and uncensored; and
- G7 has all 160 preregistered legacy-alias negative controls complete and
  matching.

Any retained capped solver trial censors the affected L pair even if an outer
status says local optimum. A failed gate withholds its claim; it does not abort
descriptive aggregation, permit imputation, or authorize a rerun with changed
caps.

## Authorization sequence

No causal outcome may execute before C2.

| Gate | Pass evidence | Current status |
| --- | --- | --- |
| C0 source readiness | exact 14-file closure; complete deterministic plan; focused suite green | pass |
| C1 retained package | canonical package receipt minted while the bounded causal-outcome census is zero; verifier passes | pending |
| C2 external custody | reviewed Git commit contains exact package receipt; canonical GitHub `origin`; purpose-bound lightweight tag resolves remotely; external-anchor verifier passes | pending |
| C3 execution hygiene | exact Windows environment; pinned seven process variables; no conflicting optimizer job; fresh four campaign roots | pending |
| C4 complete campaigns | S=1,120, M=1,120, L=560, matched-L=560; every lifecycle audit passes | pending |
| C5 analysis custody | complete bundle aggregate plus preselected full-denominator replay checks; no post-outcome source drift | pending |

The seven required process variables are:

```text
BLIS_NUM_THREADS=1
MKL_NUM_THREADS=1
NUMEXPR_NUM_THREADS=1
OMP_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1
PYTHONHASHSEED=0
VECLIB_MAXIMUM_THREADS=1
```

Each campaign must be initialized in a distinct fresh root. Every execution
command must name one inclusive contiguous ordinal range of at most 16 cells.
The four registered design identifiers are:

```text
S-restricted-fixed-state-mechanism
M-masked-main-vs-sham-production-causality
L-legacy-only-candidate-augmentation-control
L-matched-new-sham-enabled-counterpart
```

The driver intentionally exposes no sentinel or full-plan outcome command.
After every bounded invocation, retain its append-only start/completion
receipts and audit the root. Do not use outcomes to select the next range,
replace a failure, change a cap, or narrow the denominator.

## Immediate next actions

1. Complete the
   [custody owner packet](EXPERIMENT017_CUSTODY_OWNER_PACKET_V1_2026-07-28.md):
   real Git identity, public-anchor versus prospective-amendment decision,
   root license/release scope, and evidence-class dispositions.
2. Generate and review an exact path allowlist; never use `git add -A`,
   `git add .`, or `git add -f`.
3. Create the source-custody commit from that allowlist, rerun the exact source
   gate, and emit the package candidate with the pinned environment.
4. Retain the package receipt by exclusive byte-preserving creation, commit
   it, push the exact commit, create and push the purpose-bound lightweight
   tag, then retain and verify the external anchor.
5. Reserve an uncontended Windows interval and execute the four campaigns in
   bounded immutable ranges.
6. Audit all four complete denominators, publish the S/M/L bundle aggregate,
   and run the preregistered replay checks.
7. Only after the local causal gates close, continue to synthetic lowering,
   generic CSL generation, Linux compile audit, Fabric correctness, retained
   Fabric cycles, chemistry cohorts, and physical WSE-3.

## Claim boundary

This checkpoint establishes source readiness only. It does not establish that
the registered mechanism occurs, that the optimizer benefits, that a schedule
is CSL-compilable, that Fabric Simulator executes it, that chemistry workloads
contain the motif, or that physical WSE-3 is faster.
