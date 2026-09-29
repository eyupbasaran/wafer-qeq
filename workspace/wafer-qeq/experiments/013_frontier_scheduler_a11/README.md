# Experiment 013: deterministic A1.1 evidence seal

This experiment replays the bounded A1.1 backward-frontier portfolio over:

- all 50 optimal cases in the frozen exact CMPS corpus;
- the two sealed A1 adversaries (edge matching and variable-payload packing);
- the frozen CHO-105 M4 fixed-workload, fixed-placement, fixed-tree instance.

The M4 evidence records both declared policy arms and selects the canonical
19-epoch, 962-batch verifier-accepted schedule. It also records the 420-batch
global word-volume lower bound and the stronger 590-batch sum-of-directed-link
lower bound. Neither lower bound proves the selected batch count optimal.

The comparison to A1 is byte-bound to portable Experiment 012 v3 evidence
SHA-256
`20e4ca052222dfe66e6f91e5d520d4d110ad67d6a3d700e7a7945cf0b408fde7`.
The 1,406-batch exact-model schedule is labeled only as an epoch-optimal
witness: the exact model minimized occupied epochs, not batches.

The canonical evidence excludes wall-clock measurements and machine-specific
OS, Python-build, compiler, and library-version metadata. Host elapsed time
printed by the runner is noncanonical diagnostics and is explicitly not a
performance datum. No CSL image, fabric-simulator execution, or physical WSE
result is claimed.

The recorded lexicographic selection objective applies only to the policy and
horizon attempts explicitly evaluated by the bounded portfolio. It is not a
claim of global optimality or optimality over horizons the run did not evaluate.

Canonical version-2 evidence SHA-256:
`12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f`.

It supersedes the pre-portability version-1 seal
`54d7ffdc590464d92b8642f7dbc6662fa9c24ac08d36fe6d5a07675073616d26`.
Version 2 removes machine-specific canonical metadata, binds the portable
Experiment 012 v3 evidence and Experiment 010 v2 corpus, and records the
corrected bounded secondary-horizon portfolio contract.

Write the evidence only after intentional review:

```bash
python experiments/013_frontier_scheduler_a11/run_experiment.py --write
```

The default command rebuilds the record and requires byte-for-byte equality:

```bash
python experiments/013_frontier_scheduler_a11/run_experiment.py
```
