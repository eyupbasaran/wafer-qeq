# Reproduce the complete local evidence restoration

The original combined [Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-lattice-certified-integration-2026-10-01) remains byte-identical. This additive directory supplies one missing development fixture, complete local restoration/recheck records, and the preserved failed attempts. Read [RESULT.md](RESULT.md) before interpreting the pass.

1. Obtain the original combined archive and original `restore.py` from `workspace/lattice_solver_publication_20261001_v1`. Verify archive SHA256 `5e45caf309e1e15302beeaca8af7c8679cb9dd74368c809b638b8de7e76a3b4e`.
2. Run `python -B restore.py <archive> <new-empty-destination>`. It requires a nonexistent destination and verifies every blob before writing.
3. From this directory, run `python -B apply_supplement.py <new-empty-destination>`. This adds only the missing fixture, requires the exact original manifest hash, and refuses an existing target. The source file is included under `supplement/workspace/neutrality_reduction_decisions_20261001_v1/QUALIFICATION.json`; it does not require another large download.
4. Inspect the retained complete recheck records: `RESULT_V3.json`, `REPLAY_SUMMARY.json`, all four `component-p*/result.json`, `REPLAY_QUALIFICATION.json`, and the original/failed/successful captures. These results were produced with `run.py` under the one-attempt supervisor and access restrictions in [PROTOCOL.md](PROTOCOL.md).

The check harness uses this directory's `restored/` layout, the same installed Python/NumPy/SciPy environment, and the original research-window deadline. It is preserved as an exact historical reproduction recipe, **not an indefinitely runnable launcher**: do not weaken or delete its deadline guards. Future execution needs a fresh namespace and explicit new window, and an environment/remapping review for the two absolute SciPy source pins. Merely applying the supplement is not a full scientific verification.

The 844 MB materialized tree is not duplicated in Git: all its original bytes remain in the existing verified Release. This branch contains all new audit evidence and the small supplemental fixture. No claim of an external clean-machine replication is made.
