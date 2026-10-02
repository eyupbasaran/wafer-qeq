# OpenMM false convergence manuscript draft

`manuscript.tex` is a standalone English technical draft for human review. The candidate contribution is a source-explained, independently checkable numerical software defect case study, not a new CG algorithm, generic speedup or established chemistry result. `PUBLICATION_ROUTE.md` states the practical publication gaps.

The main response evidence remains 504 distinct native-PME endpoints, with 460 passes and 44 default-tolerance violations. The draft separately describes the prospective two-size boundary result, gauge sensitivity, qualified and failed replay comparisons, and the guarded-exit diagnostic. It also retains the negative three-geometry 1 V retained-history prediction and the later positive, exposed-geometry cold-zero test; these are different regimes and are not pooled to create a success rate.

The cold-zero follow-up supplies three exact eight-tolerance violations without ideal lattice symmetry. Its six nonzero controls are not residual-certified. One unsaved endpoint from a failed unit-comparison harness is retained as missing rather than classified. Both small artifact packages use only an existing official OpenMM installation and ordinary Python code, with no compiler or large source download required by the reproducer.

The built-in LaTeX compiler failed before reporting source diagnostics: `Unable to find standard directories for platform`. `COMPILE_STATUS.json` records that limitation. No PDF or rendered layout is verified; no replacement compiler was installed. Source-level checks are not presented as PDF compilation.

Before submission, a human author must review the mathematics, source correspondence, limitations, references, authorship and AI-use disclosure. External reproduction, a maintained-platform repair and practical materiality remain open. No public issue, pull request, contact or submission was made by this work.

`verify_manuscript_v2.py` binds the consequential numeric claims to saved evidence and performs limited LaTeX structure checks. The first validator and its count correction are retained. The generated `EVIDENCE_MAP.json` records the checked source hashes and explicit limits. The private GitHub archive is a review artifact, not peer-reviewed publication.
