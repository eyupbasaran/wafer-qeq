# Experiment 012: Frontier Scheduler A1

This experiment preserves the deterministic **A1 fixed-tree frontier
scheduler** result without changing the frozen exact corpus, M4 inputs, or any
earlier evidence.

## Result

A1 was replayed on the 50 cases classified `optimal` in the frozen Experiment
010 corpus. Each case uses the fixed trees embedded in that case's oracle
schedule; A1 matches the oracle epoch count on all 50:

- evaluated optimal cases: 50
- verified incumbents: 50
- exact epoch matches: 50
- maximum epoch gap: 0

On frozen M4, A1 matches the 19-epoch fixed-tree lower bound:

- epochs: 19
- batches: 2,084
- used steps: 36
- maximum batch size: 30
- maximum resident words: 196

The batch count is an explicit limitation. A1 emits 678 more batches than the
1,406-batch epoch-optimal witness and 67 more than the 2,017-batch legacy
incumbent. A1 optimizes the epoch frontier, not batch or activation count. The
exact model minimizes occupied epochs only; 1,406 is therefore not a proven
minimum batch count.

The 50/50 result is a statement about the frozen corpus, not a general
optimality claim. Independent adversarial review found two reconstructible
fixed-tree gaps, both replayed by this experiment:

- `edge-gap`: on a 3x2 mesh with ten one-edge unit values, A1 uses 4 epochs
  while a congestion lower bound plus verifier-replayed witness proves an
  optimum of 3. The horizon-3 trace's `missed_*` fields identify the missed
  operation's link, sender, and receiver; they are not root-cause attribution.
  Review isolated the actual contention to receiver PE 5.
- `packing-gap`: on a 2x1 mesh with six one-edge values of sizes
  `(6, 5, 3, 2, 2, 2)` and a 10-word batch limit, A1 uses 3 epochs while a
  volume lower bound plus verifier-replayed packing proves an optimum of 2.
  This isolates incompleteness in the bounded greedy pack candidates.

These observations are improvement targets, not regression expectations for a
future scheduler.

Canonical version-3 evidence:
`evidence/a1-evidence.json`

SHA-256:
`20e4ca052222dfe66e6f91e5d520d4d110ad67d6a3d700e7a7945cf0b408fde7`

The former version-2 digest
`60f2fdedf1afad32d639323e39a0a942fd3543c29da0ea4a1b2ee953b315414b`
is explicitly superseded and is not the version-3 identity.

Version 3 is a binding and portability revision only. It binds the regenerated
Experiment 010 v2 corpus identities, refreshes source provenance after bound
identity hardening, and excludes machine-specific OS, Python-build, compiler,
and library-version metadata from canonical bytes. It does not change any A1
schedule, count, comparison, or claim boundary.

Version 2 corrected the semantic label attached to the 1,406-batch schedule.
Version 1 called that count an exact batch reference even though the frozen
MILP objective minimizes epochs only. The schedules and all numerical counts
are unchanged. The superseded version-1 digest is
`e02d22284c6aee0998bd2b77dbbe813d866b50a7430f30814fe3f0d0ef9eecdf`.

## Reproduce

Run from the repository root:

```console
python experiments/012_frontier_scheduler_a1/run_experiment.py
```

The default command recomputes the complete record and requires byte-for-byte
agreement with the checked-in canonical evidence. It exits with status 2 and a
`failed-closed` diagnostic if a frozen input, manifest, record, source digest,
result, or evidence byte changes.

`--write` is intentionally separate and should be used only for a reviewed
revision that is meant to replace the canonical record:

```console
python experiments/012_frontier_scheduler_a1/run_experiment.py --write
```

Run the focused checks with:

```console
ruff check experiments/012_frontier_scheduler_a1/run_experiment.py tests/test_experiment012_frontier_scheduler_a1.py
pytest -q tests/test_frontier_scheduler.py tests/test_experiment012_frontier_scheduler_a1.py
```

## Frozen inputs and integrity

The runner validates the canonical bytes and SHA-256 identities of all 65
Experiment 010 case records, its manifest and summary, the frozen M4 exact
evidence manifest and every file it lists, the three M4 dataset files, and the
M4 workload, abstract profile, tree set, and legacy fingerprint. It also binds
the relevant A1 and M4 construction source files by size and SHA-256.

The exact solver is not imported or invoked. The 50 optimal corpus cases are
replayed from their frozen oracle-selected fixed trees. The remaining 11
infeasible and 4 capped records are integrity-checked but are not presented as
A1 search results.

## Claim boundary

This is host-side, abstract-profile scheduler evidence for fixed placement and
fixed trees. The known adversaries disprove general optimality for this A1
algorithm. It is not:

- a global variable-tree optimality result;
- proof that a heuristic failure means infeasibility;
- a CSL image-legality result;
- a fabric-simulator execution result; or
- a physical WSE-3 performance measurement.

The elapsed host time printed by the runner is noncanonical diagnostics only.
Canonical evidence excludes timing and machine-specific runtime metadata. No
WSE, CSL, simulator-performance, filesystem, or physical-device claim should
be inferred from this experiment.
