# Independent report claim review

Assessment: **share with the stated caveats after final source-reference additions and render QA**. No factual blocker was found in the latest inspected numerical tables or scope statements. This review did not compile/render the report, modify its sources, access SSH or run an experiment.

Reviewed snapshots:

- `report.tex`: SHA-256 `6a66cff7c3b20359b3a59910502f0fb598c0dcb4abebe3f28b18b8f1412cc124`.
- `solver-results.tex`: SHA-256 `5920f154ba017d05fa1c52d32c9d417c4052e7ae2ccbf9ac1ca33948b5996386`.

The parent is still making reference/definition additions; those later changes are outside these snapshot hashes. Earlier reviewed drafts used the names s/t for synthetic vectors, left N undefined and withheld the now-audited dual comparison. All three issues are corrected in these snapshots.

## Verified claims

1. The two measured components use the same represented principal192 matrix,7,180 coefficients,64PEs and external row-owned scalar interface. Native34,564 cycles and custom161,770–164,859 give a custom/native implementation ratio4.680303–4.769674. The report correctly includes native input redistribution and avoids attributing the entire difference to routing or a full solver. Native audit result is `c26d00b7c79b98c781b65ad297d382484ae6eabef6e9872cb176cefdc4fc1bd2`; custom audit is `cf9a31776a2aa18878b0a036ec4f0db3ab94823d30c8cbfaf6e582b9d700814f`.
2. Root-clock READY/DONE boundaries, separate wrapper controls7,621/4,278,768 output checks, no cross-PE timestamp subtraction, and compute-only static ends25,696/26,320B match the audits. No-op subtraction and dynamic-stack claims are avoided.
3. The illustrated owner(2,5) holds complete rows126–128 in the row-owned design; the native block has rows120–143 and columns48–71. Transpose(x,y)→(y,x),56 messages/168 remote values and8 local diagonal copies are correct.
4. Fullsource3000 CPU work is kept separate from the principal192 component. Synthetic A/B vectors are explicitly distinguished from the actual QEq auxiliary solutions. The report does not call the principal slice a molecule or completed full-water solve.
5. Saved controls and both matched dual table gates agree with the independently audited source. Direct/dual scalar-H totals are88/135,116/183,76/117,92/141. Their reduction range is34.75–36.61%, with one certification Hq counted per direct update or dual pair round. The explicit paired-execution caveat is essential and is present. Dual audit hash is `ab59fb7a2e2b6329864cd84007f9e6070b2562b0cb4eb4b2ba2ce6c533a70780`.
6. Raw dual convention, q=s-ut and multiplier−u, and the standard constrained inverse C(r)=Br−(B1)(1^T Br)/(1^T B1) are consistent with the source. B is symmetric positive definite in the checked local actions; the report does not imply that sampled global curvature is a global SPD certificate.
7. Historical CHO105 full-loop profiling is acknowledged, while new native/water3000 full-solver profiling remains incomplete. Old timing shares are not transferred to new matrices. The new custom phase windows are labeled protocol windows, not pure network fractions.
8. Exact-three99.5226% lower bound, partial METIS outcomes, incomplete full-water device readback, FP32 residual-stability limitations and different neutrality contracts are accurately stated. A timeout is not promoted to a performance measurement or proof of deadlock.

## Instructor feedback and remaining improvements

The report now addresses the central requests: chemistry model, exact matrix/vector ownership, what each PE computes, native comparison, calibrated measurement boundaries, conventional grouping controls and clear limits. It correctly leaves full new-solver profiling, held-out chemistry and publication novelty open.

Two small substantive additions were recommended to the parent:

- Define the conventional strength grouping and its common placement; otherwise the central baseline label hides its construction. Verified source `water3000_memory_feasibility_20260909/v1/count_partitions.py:58–85` seeds the lowest unassigned row, greedily maximizes the accumulated sum of normalized couplings `|H_ij|/sqrt(H_ii H_jj)` until three rows, with lowest-index tie break. The saved controls then share periodic-centroid Morton placement, implemented in `standard_partition_solver_v1/placement.py:6–26`. Its byte-identical current saved-control copy has SHA-256 `91dae9a491bf0ccd533896180c1947b4a3fdd9c7dfd45e8fafd0b0b5877adde5`. This is independent strength-three, not the older strength-six grouping split into triples.
- Add concise primary references in the appendix to answer the explicit related-work request. The parent received the three references below and will verify their pages before finalization.

Optional wording precision: the native path “forwards sparse partial row sums to their output owners.” The current “combines them along rows” is broadly consistent but could imply that intermediate PEs merge every upstream partial. The inspected source extracts values for the local output owner and forwards the remaining coach; it does not perform a running in-network merge of all block partials.

## Three primary reference candidates already preserved locally

1. **Cerebras Systems, Hypersparse SpMV example**, pinned sdk-examples commit `06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1`: <https://github.com/Cerebras/sdk-examples/tree/06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1/benchmarks/spmv-hypersparse>. Local `sdk_baseline_v1/host/SOURCE_INVENTORY.md` authenticates the original11-file closure and disclosed derivative. Supports native2D ownership/transport, not stock equivalence after our modifications.
2. **Gould, Hribar and Nocedal (2001)**, *On the Solution of Equality Constrained Quadratic Programming Problems Arising in Optimization*, SIAM Journal on Scientific Computing23(4),1376–1395: <https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf>. Preserved `exact_source_solver_screen_v1/ALTERNATIVE_SOLVER_BASELINE.md` identifies reduced/projected preconditioned CG, scaled constraint projection and rounding-related feasibility loss. Supports the standard numerical baseline, not a QEq or wafer-specific novelty claim.
3. **O'Hearn, Alperen and Aktulga (ICS2019)**, *Performance Optimization of Reactive Molecular Dynamics Simulations With Dynamic Charge Distribution Models on Distributed Memory Platforms*: <https://par.nsf.gov/servlets/purl/10110353>, DOI <https://doi.org/10.1145/3330345.3330359>. The preserved primary-source review identifies reactive-MD charge solves with sparse approximate-inverse preconditioning and single-allreduce/nonblocking PIPECG. It is an important warning that ordinary dual PCG is not the strongest communication-reduced solver baseline. No detailed external speedup is asserted here.

The validation skill guided this review toward the actual comparison and teacher requests. Numerical claims were checked against preserved independent audits; this is not a new raw-trajectory audit or a visual-layout approval.
