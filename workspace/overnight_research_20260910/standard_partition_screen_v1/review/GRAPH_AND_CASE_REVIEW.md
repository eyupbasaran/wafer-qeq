# Independent graph and partition-case review

No concrete source-level blocker was found. This review does not import or call PyMETIS and executes no partition or solver. Native ABI qualification and actual labels remain separate prospective gates.

## Graph fidelity

`independent_graph.py` reconstructs the exact frozen source off-diagonal coordinates and each integer weight independently, without calling the graph builder or its validation functions. All1,256,866 directed coordinates and mirrored weights match. The628,433 undirected weights use the specified scalar normalized-strength formula once per pair. Range1..1024, directed sum61,611,602, canonical pointers, unit vertex weights/sizes, equal target metadata and all array hashes match. The original Hessian is unchanged.

The successful record is `graph-source-audit-v1/result.json`; auditor SHA256 is `7a4322d9dd9bb93c11edc8558b23f946121008eed824ccb7f226d406921fe204`. This is a graph-fidelity audit, not an extra source partition case. Two hand-authored tiny objective checks use fixed labels; no source labels are generated.

Quantization is substantial:213,527 of628,433 undirected edges (33.9777%) share weight1. This is explicitly present in the frozen histogram and does not invalidate the fixed baseline. The integer weighted-cut objective must remain distinct from later unquantized-strength or preconditioner-quality metrics; selecting a different quantization after outcomes would require a new declared experiment.

## API and objective semantics

The tagged2025.2.2 Python interface has no `vsize` argument and supports `CSRAdjacency`, native integer dtype discovery and explicit `recursive=False`. Thus the tiny2-way calls also use k-way mode. Passing `tpwgts=None` avoids Python-list normalization. The actual wrapper forwards null vertex sizes; the bundled graph setup creates unit sizes for VOL. The code's source/destination-owner pair interpretation of unit volume matches unique inbound vertex copies on a symmetric graph. This is not a mesh-hop or latency objective. [Tagged Python API](https://github.com/inducer/pymetis/blob/v2025.2.2/pymetis/__init__.py), [native wrapper](https://github.com/inducer/pymetis/blob/v2025.2.2/src/wrapper/wrapper.cpp), [graph setup](https://github.com/inducer/pymetis/blob/v2025.2.2/src/metis/libmetis/graph.c).

The six fixed source cases preserve two seeds each for unweighted CUT, unweighted VOL and normalized-strength weighted CUT. The requested ncuts1/niter10/ufactor1/numbering0/contig0/minconn0 settings and raw option sentinels are retained. Recorded k-way defaults agree with tagged SetupCtrl: METISRB initialization, GREEDY refinement and SHEM coarsening. This is version-source interpretation; no undocumented runtime option value is inferred from outcomes. [Tagged options implementation](https://github.com/inducer/pymetis/blob/v2025.2.2/src/metis/libmetis/options.c).

## Guard and preservation review

The software gate checks the isolated wheel-file inventory, binary/Python origins and hashes, Python3.11/machine/libc ABI metadata, no preimported PyMETIS, no bytecode writes, actual public signature, option-array bounds and signed native integer width. Runtime-loaded typing_extensions is separately recorded. These checks do not promise that all native calls will succeed; the three tiny calls remain necessary.

The single-call helper preserves original returned labels before objective/cardinality checks, rejects noninteger/range-invalid labels, counts cut once per undirected edge and verifies VOL by a second independent halo count. Unequal cardinalities remain saved and ineligible; there is no label repair, replacement seed or implicit retry. Canonical/native arrays and raw options are checked for mutation. The parent runner, not this helper's elapsed-time receipt, enforces process bounds and the shared partition-plus-later-solver budget.

All existing15 tests were read: they use small synthetic matrices and a fake API, including bad objective, mutations, exception, noninteger output, exclusive paths and unlisted seeds. The test module does not call the actual source graph or real partitioner. Physical placement, row mapping, numerical/preconditioner behavior, total solve time and generic novelty do not follow from this baseline-preparation gate.
