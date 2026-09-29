# Primary-source checks, 26 September 2026

These checks constrain novelty claims. They are not an exhaustive literature
review and do not assert first discovery within the project.

## Two-dimensional SpMV and waiting-time interpretation

Saho Orihara, Koki Sakai and Takaaki Miyajima, *Towards Acceleration of Sparse
Matrix-Vector Multiplication on the Cerebras CS-2*, SCA/HPCAsia 2026 poster P-254.

The poster evaluates 2D-block SpMV using the SDK simulator. It maps matrix blocks
to a PE grid, broadcasts vector components vertically and reduces outputs
horizontally. Its fixed Poisson3Da case has 13,514 rows and 352,762 nonzeros.
It reports 238,854 cycles at 30x30 PEs and 110,133 at 60x60. Its phase analysis
attributes substantial apparent communication/reduction time to waiting for
imbalanced computation. These are the authors' reported results, not our
reproduction. The official archive lists an Outstanding Student Poster Award.

Implication for our work: 2D mapping, per-PE phase heatmaps and the observation
that waiting can reflect load imbalance cannot be presented as our novelty.
Our possible distinction concerns accuracy-qualified full QEq solves and
memory/performance tradeoffs, which still require experimental demonstration.
The poster does not report such a QEq comparison. Its cycles cannot be compared
directly with ours because the matrix, implementation and measurement differ.

Sources: [poster](https://www.sc-asia.org/2026/data/poster/post254.pdf),
[accepted posters](https://www.sc-asia.org/2026/submit/accepted-posters.html),
[awards](https://www.sc-asia.org/2026/submit/awards.html).
PDF text and table were inspected. The web screenshot path was unavailable;
no visual color/heatmap-value inference is used here.

## Software precision on Cerebras

The SC25 csDF poster and summary describe a software double-float library for
Cerebras CS-2, including arithmetic/transcendental operations and a GEMM
demonstration. It is prior work on increasing arithmetic precision in software
on this architecture. It does not establish an accuracy-qualified QEq/SpMV
comparison matching ours. Compensated or extended precision on Cerebras by
itself is therefore not a defensible first-of-its-kind claim for our work.

Sources: [official SC25 archive](https://sc25.supercomputing.org/proceedings/posters/poster_pages/post112.html),
[summary](https://sc25.supercomputing.org/proceedings/posters/poster_files/post112s2-file3.pdf).
Use the official SC25 metadata rather than the unfilled conference/year/DOI
template text in the summary PDF.

## Variable-accuracy Krylov products

Simoncini and Szyld's *Theory of Inexact Krylov Subspace Methods and Applications
to Scientific Computing* already develops a framework for controlled inexact
matrix-vector products and convergence. The publisher abstract explicitly
states an exact-arithmetic assumption for its computable inexactness criteria.
Our proposed ordinary-Hp/accurate-Hq policy is therefore not a new general idea
of selective accuracy. Its finite-precision QEq behavior and accepted total
cost on Cerebras would need direct evidence; this abstract does not prove them.

Source: [SIAM publisher abstract](https://epubs.siam.org/doi/10.1137/S1064827502406415).
Only the abstract and publication metadata were used for this comparison.

## Compiler ordering: unresolved implementation question

The public CSL syntax documentation describes tied input/output register
constraints and volatile inline assembly. It does not explicitly guarantee
that an empty tied-register assembly expression prevents FP contraction or
reassociation. The proposed identity-barrier use is an inference, not a
documented or compiled guarantee. Builtin listings for separate multiply, add
and multiply-add operations likewise do not prove contraction rules.

The retained production compiler is rel-sdk-2.10.0; the accessible documentation
mirror is labeled SDK 1.4.0. A future tiny compile/disassembly test must use the
actual compiler and flags. No such test was run in this window.

Sources: [CSL inline assembly](https://cerebras-sdk-docs-140.netlify.app/csl/language/syntax#inline-assembly-expressions),
[CSL builtins](https://cerebras-sdk-docs-140.netlify.app/csl/language/builtins).
