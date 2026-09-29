# Exact-three ownership sharply limits internal-edge locality

The independently authenticated source graph has 3,000 vertices and 628,433 undirected off-diagonal edges, represented by 1,256,866 directed off-diagonal CSR entries. Diagonal entries are excluded from this count. The graph is simple: one numerical coefficient per canonical row/column coordinate, with exact symmetric counterpart. These counts come from the preserved source-to-graph audit; no new source computation was performed for this note.

Suppose ownership is a disjoint exact cover by 1,000 owners, each holding exactly three rows and their corresponding vector entries. At most C(3,2)=3 undirected edges can be internal to one owner. Therefore:

\[
E_{\mathrm{internal}}\le 1000\binom{3}{2}=3000,
\qquad
E_{\mathrm{cut}}\ge 628433-3000=625433.
\]

The resulting remote directed off-diagonal count obeys

\[
\mathrm{nnz}_{\mathrm{remote,offdiag}}\ge
1256866-2(3000)=1250866,
\]

or at least **99.522622%** of all off-diagonal entries. This is an elementary capacity bound, not a novel graph theorem or an achieved optimum. It also assumes the only locally resident vector entries are the owned ones before halo exchange; replication/caching would change that residency statement.

The bound limits how much exact-three grouping can improve the fraction of matrix entries whose input values are owned locally. It does **not** bound unique halo volume: several rows of an owner may reuse one remote vector entry. It also does not determine source peer counts, packet aggregation, routing distance, multicast sharing, contention, latency or overlap. A small number of strong internal coefficients can matter disproportionately for block preconditioning even when the internal edge count is small. Consequently internal-nnz percentage alone is an unsuitable decision metric for this research direction. A communication-volume/hypergraph view remains relevant, alongside actual numerical convergence and measured communication behavior.

The two returned CUT partitions do not satisfy the exact-three premise. Both have 65 empty parts, 740 parts of size3 and 195 parts of size4. Thus the 3,000-edge internal-capacity bound cannot be applied to those memberships as a theorem. Their own cardinality histogram permits at most 740*C(3,2)+195*C(4,2)=3,390 internal undirected edges, giving a different cut lower bound of625,043. Their actual cut626,274 is above both numerical bounds, but this coincidence does not restore the missing exact-three premise.

This limitation is specific to the current highly connected source frame and fine-grained ownership contract. It is not evidence that graph partitioning, volume objectives or larger rows-per-owner choices are generally ineffective. It is also not evidence in favor of a new custom method merely because the fixed exact-three METIS eligibility gate failed.

Evidence: `standard_partition_screen_v1/review/graph-source-audit-v1/result.json` (SHA-256 `0f248a50f704dd7a599217a9e197dcf034c0471232b09038ce00dd28d1bf772d`) and the independently checked V2 original labels in `review/actual-partial-audit-v1/result.json` (SHA-256 `1eb5b6697b1668e90cd4124af70f3f0385950e2cff3142961532387bf15243f2`).
