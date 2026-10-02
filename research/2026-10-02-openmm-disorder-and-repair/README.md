# OpenMM disordered geometry and repair diagnosis

This checkpoint adds three exact default-tolerance violations on disordered electrode sheets, while retaining a failed generalization test on those same geometries. It also distinguishes two diagnostic repair interventions and supplies a working manuscript. The supported research candidate is a numerical software verification case study, not a new solver, production-chemistry result or guaranteed publishable paper.

## Results and limits

| Study | Supported result | Important limit |
| --- | --- | --- |
| Disordered 1 V retained-history prediction | Zero of three predicted identical-vector witnesses; five of six charge-comparison gates fail | Negative prediction, not an acceptance certificate and not discarded |
| Later cold-zero test on the same exposed geometries | Three exact violations, each at eight times the unchanged default tolerance | Different small-target regime; not a held-out rescue of the 1 V result |
| Nonzero controls in the cold-zero test | Six nonzero returned vectors | Their residuals were not independently certified |
| Guarded exit versus projected alpha | All eight diagnostic final states pass native residual and charge comparison gates; shifted cases take four versus one updates | Same-author source-order replay, not production-patch validation or a runtime speedup |
| Standalone cold-zero artifact | Seven unit tests and nine full-vector hash matches on this host | Not external replication |

The principal earlier response cohort stays **504 distinct endpoints: 460 native-PME passes and 44 violations**. Thirty size-boundary endpoints, fifteen disordered retained-history endpoints, nine cold-zero endpoints, diagnostic states and artifact repetitions remain separate. One first-attempt cold-zero vector was lost to a unit-comparison harness failure before serialization; it is retained as missing, not classified. The recovery changes only unit extraction and check order.

## Start here

- [Small disordered cold-zero reproducer](evidence/openmm_disordered_zero_artifact_20261002_v1/README.md), with a 6,228-byte ZIP in the private Release. It needs an existing OpenMM installation, not a compiler or the full archive.
- [Cold-zero result and exact scope](evidence/openmm_disordered_zero_20261002_v2/RESULT.md).
- [Negative disordered retained-history result](evidence/openmm_disordered_pair_20261002_v1/RESULT.md).
- [Guarded-exit diagnostic](evidence/openmm_guarded_gauge_diagnostic_20261002_v1/RESULT.md).
- [Manuscript draft and limitations](evidence/openmm_manuscript_20261002_v1/README.md), [LaTeX source](evidence/openmm_manuscript_20261002_v1/manuscript.tex), and [publication route](evidence/openmm_manuscript_20261002_v1/PUBLICATION_ROUTE.md).
- [Previous principal evidence checkpoint](../2026-10-02-openmm-gauge-boundary/README.md).

The manuscript PDF compiler failed with an infrastructure diagnostic; only source and limited structural checks are available. One earlier gauge replay correspondence gate still fails. Optimized CPU and water-response work remain blocked without a workaround. There is no MD, external reproduction, optimized-platform result, established chemical consequence or qualified universally safe patch.

## Complete incremental custody

The full ZIP is **10,503,898 bytes**, covering every regular file in six named completed directories: **310 logical files, 62,264,791 logical bytes, 218 unique payloads**. It contains all raw arrays, native diagnostic inputs and gradients, displaced coordinates, unsuccessful predictions, the first failed harness, recovery, qualification and manuscript limitations. This is complete for the six named directories, not for the whole workspace or all earlier dependencies.

[MANIFEST.json](MANIFEST.json) defines every archived file. [ARCHIVE_RECEIPT.json](ARCHIVE_RECEIPT.json) binds the ZIP hash. [RESTORATION_AUDIT.json](RESTORATION_AUDIT.json) records fresh-directory restoration of every file and a same-host restored-code check. [restore.py](restore.py) verifies and restores without executing archived evidence or overwriting files. The Git-readable subset is explicitly indexed in [READABLE_MANIFEST.json](READABLE_MANIFEST.json); larger raw files are in the Release, not silently omitted from preservation.

The [private Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-disorder-and-repair-20261002-v1) is associated with branch `research/openmm-disorder-and-repair-20261002-v1`. Publication is confirmed only by its separate upload receipt. Prior evidence and dependencies remain in the [gauge and boundary](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-gauge-boundary-20261002-v1), [stopping contract](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-stopping-contract-20261002-v1), and [native constant-potential](https://github.com/eyupbasaran/wafer-qeq/releases/tag/conp-native-static-20261002-v1) Releases. All old branches and tags are preserved.

No public upstream issue, PR, maintainer contact or submission has been made. External novelty/usefulness judgment and human scholarly review remain necessary. The earlier QEq result establishes a complete accepted solve but no custom full-size speedup; the CHO105 benefit remains case-specific. These old claims are not changed by the OpenMM findings.
