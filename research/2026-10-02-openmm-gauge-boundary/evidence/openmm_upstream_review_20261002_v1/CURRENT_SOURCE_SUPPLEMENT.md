# Current release and source-body check

At 05:58 UTC on 2 October 2026, the read-only GitHub API reports OpenMM 8.6.1
as the latest release, published 11 September 2026. Default branch `master`
resolves to `5ee2cba0ccbfe5e11cd9f814470aa2b454180927`, dated 1 October 2026.

The complete `ReferenceConstantPotentialCGSolver::solve` body, delimited by
the next constructor definition and with newline normalization only, has
SHA256 `6790699499b834602b4a81b5cef6b544ad971eb5dedf1ad47dffad080115fce4`
both at that head and in the tested release source. The raw retrieved source,
API outputs, exact command records and `CURRENT_SOURCE_CHECK.json` preserve
this comparison. The current default-branch binary was not built or executed.

This closes a source-freshness question, not novelty or external replication.
No upstream issue, PR, comment or maintainer message was posted.

Sources: [release](https://github.com/openmm/openmm/releases/tag/8.6.1),
[retrieved source](https://github.com/openmm/openmm/blob/5ee2cba0ccbfe5e11cd9f814470aa2b454180927/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp).
