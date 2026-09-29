# Additional primary work checked on 23 September 2026

## Two-dimensional SpMV already evaluated in the SDK simulator

Orihara, Sakai and Miyajima, *Towards Acceleration of Sparse Matrix-Vector Multiplication on the Cerebras CS-2*, SCA/HPCAsia 2026 poster: https://www.sca-hpcasia2026.jp/data/poster/post254.pdf

The authors partition a Poisson3Da matrix (13,514 rows, 352,762 nonzeros) over 30-by-30 through 60-by-60 PE grids. They report simulator cycles, per-PE phase heatmaps and strong scaling. Their interpretation is that nonzero imbalance and resulting staggered phase arrival dominate their example. This is one SpMV study, not a QEq solver or a matched comparison to our matrix and numerical policy.

Implication for us: merely implementing two-dimensional SpMV, reporting scaling, or noticing that apparent communication wait can originate in compute imbalance is not a sufficient novelty claim. We must compare accepted complete solves, account for matrix/mapping differences, and avoid identifying phase maxima with global elapsed time.

## Software higher precision on Cerebras already demonstrated

Nagashima et al., *csDF: a double-float arithmetic library for the Cerebras CS-2*, SC25 poster extended abstract: https://sc25.supercomputing.org/proceedings/posters/poster_files/post112s2-file3.pdf

The library represents numbers with two FP32 components and implements arithmetic and transcendental functions. The authors report roughly 48 fraction bits and a naive matrix-multiplication evaluation, reaching 8.09 T DF-Flops/s, approximately 1/43 of their cited SGEMM peak. Its exponent range and precision should not be described as IEEE FP64. The PDF contains unfilled ACM template metadata; cite the SC25-hosted artifact and verify final bibliography before submission.

Implication: software compensation or higher-precision emulation on Cerebras is established. A possible contribution would need to show when limited precision is necessary for an accepted workload and how selective use changes complete-solver cost, against relevant alternatives.

## Additional work located but content unavailable

Maya Taylor's primary website https://mayantaylor.github.io/ lists *Spatial Dataflow at Wafer Scale: SpMV on the Cerebras WSE* (2026 CSGF Program Review) and *SpMV for AMG on the Cerebras Wafer-Scale Engine* (2026 Colorado Conference on Iterative and Multigrid Methods). Linked PDFs returned access failures through the web tool. No methodological or results claim is made from those titles.

## Research claim boundary

These sources do not establish that our exact study is already done. They do establish that an implementation-only SpMV or compensated-arithmetic story needs a much stronger contribution than novelty of the target platform. No priority/first-ever claim is supported by this search.
