# QEq source qualification for the first evolved geometry

10 September 2026, before any new source-QEq or candidate-policy outcomes.
The fixed sample is R1_1000, at 0.5 ps, selected by the unchanged six-snapshot
protocol. Bind the accepted source audit
afd22c70b8a6eb2763cb8eb1ebec9b5f53fbc67be4016cc8a401b38df2c9f508 and state dump
7c32bd4f090331bb281486832eedf075a0755d9acb214ffe08f17e7db2897699.

Prepare a fresh charge-style LAMMPS data file from the exact step-1000 atom IDs,
types, coordinates and native MD charges. Preserve the original pinned cell and
masses. Wrap coordinates into that periodic cell and set image flags to zero;
record the periodic equivalence error. Retain all original files separately.
The original input's physical settings and velocity seed remain unchanged.
Replace only run20 by run0 and add a sorted17-digit id/type/x/y/z/q dump.
The two arms differ only in stock versus exporter binary/fix name.

One new SSH connection to ubuntu@13.48.56.68 with crbrs.pem, strict host-key
checking, BatchMode=yes, ConnectionAttempts=1, no retry or preliminary connection.
Fresh remote namespace /home/ubuntu/qeq-r1-1000-source-20260910-v1.
Execute at most one stock run0 then one exporter run0, sequentially. If stock
fails, do not launch exporter. Each owned serial child:60CPU/90wall seconds,
6GiB address space,96MiB per-file. Entire namespace128MiB, sampled512MiB free
disk floor; total transport240s including bounded owned-child cleanup. Capture
and retrieve all bounded files in the same connection. All writes remain in the
fresh namespace; never clean up or overwrite any prior or partial evidence.

No integrated MD, new dataset, compiler, simulator, physical hardware, software
installation, tolerance change or candidate solver is included in this source
pair. Fresh-fix zero predictor history is required. The captured raw timestep0
is explicitly linked to evolved geometry R1_1000; it is not the initial geometry.

Before candidate evaluation, independently enumerate every periodic atom pair
inside the10Angstrom cutoff and reconstruct its shielded/tapered interaction
using pinned force-field parameters. Keep raw zero-valued cutoff pairs for
inventory checks; eliminate exact matrix zeros only after assembly. The cell is
larger than twice the cutoff, so this case permits one image per distinct pair;
check this premise rather than assuming arbitrary periodic duplicates are errors.
Compare exact canonical pair inventories, IDs/types, geometry, CSR sparsity and
values (2e-12 absolute), independent of the exported edge list. No old edge counts,
matrix hashes or references may be reused.

Retain the prior source gates: byte/parsed-identical stock/exporter dumps, raw
b_s=-chi and b_t=-1, zero s0/t0, native tolerance1e-6/maxiter400/history4, source
counts below maxiter, independently recomputed weighted residual no larger than
max(1.05*tolerance,5e-14), charge reconstruction5e-12*max(1,maxabs(q)), and absolute
neutrality1e-10 e. Record source work separately from host validation. All limits
and rules are prospective, and failures are retained. No post-outcome retuning.

Local preparation/synthetic tests use at most10CPU/active-wall seconds per
assigned component. Independent geometry reconstruction and final sparse source
validation each have a120second single-thread local budget. Root reviews code,
tests and exact prepared identities before actual remote execution or large
local evaluation. Preserve inspectable scripts and machine-readable evidence.

A passing source gate establishes this snapshot operator, not chemical accuracy,
equilibrium, a positive-definiteness proof, candidate convergence or speedup.
A new represented-H32 reference and independent audit follow in their own
prospectively specified local gate; they are never taken from the old frame.
