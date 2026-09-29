# Experiment 003: matrix-free QEq application

## Research question

Can a chemistry-derived QEq interaction be applied from resident geometry and
neighbor metadata without storing a generic dense or CSR Hessian?

This experiment must define the actual interaction, cutoff, shielding, units,
and neighbor representation. The existing WSE 7-point stencil is not a valid
QEq operator and will not be presented as one.

Compare:

- explicit dense reference;
- explicit sparse/neighbor representation;
- matrix-free coefficient reconstruction;
- one RHS versus fused two RHS.

