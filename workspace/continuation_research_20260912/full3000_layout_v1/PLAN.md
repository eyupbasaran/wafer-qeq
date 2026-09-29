# Full water3000 frame-997 layout, v1

This continuation measures structural feasibility for one fixed native 2D layout:
3,000 rows, 40 columns by 25 rows of PEs, 120 matrix rows by 75 columns per PE,
and three owned vector entries per PE. It does not run a solve or a matrix-vector
product. No VM, compiler, SDK runtime, reference solver, or scientific timing is
needed for this unit. Existing evidence and user artifacts remain unchanged.

The exact input is the already qualified frame-997 FP32 CSR archive:
`762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421`
(5,605,107 bytes), with manifest
`8a329fb656488e60bde7434143c3ab0021e81db9f12610b58467d303e21dee65`.
The older timestep-zero matrix and its block capacities are excluded.

## Work and checks

1. Test a coordinate-only ownership permutation and a three-phase matching
   schedule on small rectangles and 40x25. Preserve every vector lane. Use
   disjoint 16-bit epoch, 6-bit kind and 10-bit physical-sender fields.
2. Run one bounded local structural census of the pinned CSR. Check canonical
   pointers, sorted unique columns, finite nonzero FP32 entries and positive
   diagonal. Count per-block entries and row/column occupancy; no coefficients
   are changed. These checks do not establish positive definiteness.
3. Report uniform-capacity SDK bulk allocation and alignment, including count
   arrays and the qualified row-scratch fix. Keep proposed solver/Kahan arrays
   and unknown compiled overhead separate. Positive data-only remaining budget
   does not qualify device fit.
4. Independently recount from the source CSR with a separate implementation,
   and audit output identities and the rectangular communication schedule.
5. Record the implementation requirements and a prospective endpoint contract.
   Preserve the prior strict native sqrt bit-matching failure. Do not derive a
   universal error bound or performance claim from the prior scalar test.

Producer and independent audit each run inside the existing single-child
`local_once.py` watchdog (180 seconds maximum), with a 170-second internal
guard, sampled RSS cap 2 GiB and output cap 64 MiB. Output roots are exclusive;
no automatic retry or overwriting. Synthetic code tests are separate from the
actual matrix census. This unit does not allocate a full SDK matrix payload.

The next scientific milestone is one integrated full-water accepted solve,
including actual Hp, fresh q-to-Hq checks, and independently verified endpoint.
This unit is preparation for that milestone, not a research speedup result.
