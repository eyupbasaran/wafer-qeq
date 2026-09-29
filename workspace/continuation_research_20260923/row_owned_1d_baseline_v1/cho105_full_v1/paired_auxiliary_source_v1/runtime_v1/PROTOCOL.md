# Uncentered paired auxiliary full native solve: source-only runtime preparation

Use exactly candidate-v2, ABI8, original complete CHO105 frame0/identity atom
order, 7x5 owners and three atoms per owner. One cold session and external start;
only original chi and Jacobi B are uploaded (840 wire bytes). No centered RHS,
warm start, q55 input, per-iteration readback, solver retry or gate change.

Read ten cold arrays, one prepared chi/B echo, and21 final arrays:32 D2H calls.
The entire CAP196 coefficient and column buffers, including padding, and all four
row pointers are checked before and after on all35 PEs. No global-q replica is
read. Complete start/end matrix persistence does not establish continuous
corruption detection or complete-gather correctness. These reads are outside
the native auxiliary resident clock. The clock still excludes local startup
initialization and includes startup collective through terminal consensus.

The existing source-specific terminal auditor is unchanged. It checks counts,
branches, original charge gates and FP64 endpoint quality, with charge/gradient
replay conditioned on captured native divisions. It does not certify all native
PCG steps or division/sqrt accuracy. Cap, refinement-cap, stagnation and numerical
error remain scientific outcomes, not accepted endpoints.

Operational preparation is deferred until actual full-ABI8 compile, all35 ELF
memory/CSR checks, exact receipt/ACK and successful paired component qualification.
Source generation and mocked SDK tests do not satisfy those native gates.
The root chooses the finite runtime bound before operational preparation.
