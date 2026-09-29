# A2 development joint optimizer boundary

The bounded A2 joint optimizer is a synthetic development kernel, not an
activation, validation, held-out, or evidence path.  Every public generator,
optimizer, and certifier call requires an opaque
`A2DevelopmentOptimizerScope`.  The scope can be opened only from a
development-only `A2Authorization` and a workload whose complete provenance
is exactly `("cohort", "development")`.  Its canonical digest binds the exact
workload, abstract profile, and protocol authorization digests, and every use
recomputes the available bindings.  Results and certificates remain
permanently evidence-ineligible.

The scope prevents a caller from relabeling validation or held-out provenance
with a free string.  It does not, by itself, cryptographically prove the
real-world origin of a dataset.  Such provenance requires a separately
reviewed upstream allowlist or content-addressed dataset authority before any
confirmatory use.

For each incumbent, the optimizer enumerates only its frozen deterministic
portfolio: pruned XY, pruned YX, shortest-path union when unique, and a
congestion-priced terminal attachment.  This portfolio is not the set of all
legal multicast trees; a 3×3 regression exhibits an omitted monotone shortest
path.  Accordingly, `candidate-portfolio-local-optimum` means only that the
complete generated portfolio for the final incumbent contained no accepted
strict improvement.  It does not mean all-tree local optimality or global
joint optimality.

The certifier independently reruns every first unique fixed-tree solve under
the retained exhaustive options, replays the exact value/family candidate
sequence, checks chronological cache and solve counts, reconstructs every
strict descent, and verifies the terminal reason.  A partial final candidate
group is valid only when the next generated tree is unseen and the exact
candidate-solve cap has been reached.  Descent-cap completion requires an
accepted final group; portfolio completion requires a complete non-improving
final group or an empty next portfolio.

These checks certify deterministic implementation sequence and bounded
termination only.  They make no validation/held-out, dataset-origin,
activation, CSL legality, Fabric Simulator, WSE-3 performance, all-tree, or
global-optimality claim.
