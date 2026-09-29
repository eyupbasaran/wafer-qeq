# Root source review

Reviewed the complete exact-gather deriver, offline transfer model and tests, full resident-preview diff, standalone generator, standalone preservation tests, protocol, and engine adaptation diff. The frozen standalone manifest is `efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580`.

The candidate changes one kernel. It preserves the three full CSR rows per owner, all matrix source modules, scalar collective implementation, exported ABI, input validation, signed-zero canonicalization, row arithmetic, and READY-to-DONE timing boundaries. The source model checks ownership and transfer ordering under four schedules. It does not qualify SDK reservations, finite queue behavior, emitted instructions, or timing.

The directional send buffers are disjoint from newly received regions within a stage. Both streams retire before stage advancement and before synchronous row arithmetic reuses descriptor registers. The standalone guard permits one epoch. Independent review also found no concrete source-level route or callback blocker. Compilation remains necessary to admit actual resources and static memory.

The prospective native comparison retains the same saved q55 input and 26-read workflow. All 3,000 output words must match the preserved SUM-gather baseline bitwise, in addition to passing its independent numerical gates. Eight native replicated-vector samples must not be described as complete replica verification. Any claimed cycle change must use the matched 1D READY-to-DONE interval and be reported separately from simulator wall time. No speedup is established at this stage.
