# Complete local restoration: verified with one explicit supplement

The published combined archive was restored into a fresh directory. Every original **9,306 file / 843,825,370 payload byte** was checked against its manifest. The restored scientific files, rather than the original experiment directories, then supported the original complete solver reconciliation and all **1,828 independent component arithmetic checks**.

The first development-qualification replay failed before its first fixture because one historical fixture JSON was absent from the combined archive. That failure is preserved. Exactly **one 26,819-byte file** was recovered from the earlier verified reduction-decisions Release, using both whole-archive and blob hashes. With this explicit supplement, the unchanged qualification script passed **21 fixtures, five transition probes, seven invalid-input refusals and five deliberate-corruption refusals**. The base archive alone must not be described as sufficient to rerun development qualification.

The complete restored reconciliation rechecked exact final neutrality for all 840 saved solver outputs and compared 4,536 legacy arrays and 4,536 certified arrays to their respective preserved parents. All numerical and nontiming outputs match the archived results. This reruns the saved-result reconciliation, **not** every solver recurrence, every H product, or the full independent matrix/residual audit. No new solve or H product was run.

The first final-comparison script also failed because it treated nested development filter/fallback durations as invariant. A recorded leaf-by-leaf difference classification proves that only those rerun-duration fields and the top-level qualification duration differ. A narrowly corrected comparison passed without repeating qualification or science. Both failed captures and both comparison versions are retained; no numerical mismatch was filtered out.

Finally, all 9,306 original files and the original manifest were rehashed unchanged, with exactly the single declared fixture addition. Python audit-hook records show zero reads from the original scientific workspace during the three arithmetic/reconciliation processes. Installed Python/NumPy/SciPy files remain permitted and pinned runtime-source checks still apply.

## What this improves, and what it does not

This closes the previously untested full local restoration path and fixes a real packaging dependency omission. It does not add independent chemical evidence, timing repetitions, external replication, native execution or publication novelty. It uses the same machine and installed numerical runtime. The archived source freeze contains absolute Windows paths for two SciPy source files; a fresh-machine environment/remapping workflow remains untested. The Python access hook is a recorded in-process guard, not an OS-level hostile-code sandbox.

Use `RESULT_V3.json` as the final machine-readable outcome, with `SUPPLEMENT.json`, `QUALIFICATION_DIFF_CLASSIFICATION.json`, access logs and all terminal captures. The original `RESULT_V2.json` was never produced because its comparison failed. `compare.py` remains an unexecuted first draft; `compare_v2.py` is the preserved failed comparison and `compare_v3.py` is its narrow metadata correction.

No old archive, result, source or threshold was overwritten. No VM action occurred in this restoration study. Publication readiness and the remaining contribution gates from the stopping-contract review are unchanged.
