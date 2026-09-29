# M4 Gate F0 preregistration: packed exact versus graph-selective multicast

**Frozen:** 2026-07-25, before any M4 CSL compilation or retained Fabric
Simulator timing.

This document is prospective and append-only. Any necessary change will be a
separately dated amendment made before the affected retained measurement. M1,
M2, M3, Gate E, and their sealed evidence remain unchanged.

## Scope

Gate F0 tests one communication-only mechanism at CHO105 frame zero:
graph-selective pruning of a packed, 20-stage row/column multicast. It is not a
full-solver, scale, hardware, energy, or general chemistry-performance claim.

## Bound inputs

- dataset: `lammps-reaxff-cho105-exact-v1`
- chemistry payload SHA-256:
  `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83`
- source-evidence payload SHA-256:
  `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74`
- source timestep: `0`
- mesh: `15 x 7`, row-major owner mapping
- owners / RHS values per owner: `105 / 2`
- fixed-union edges / maximum degree: `2,074 / 66`
- M4 schedule fingerprint:
  `8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3`
- schedule generator SHA-256:
  `7ac2b769b1ca13fe082581cf2585a7858035841071ad57bff4e9202def2c7a57`
- host qualification test SHA-256:
  `3ac6ab655415ecc8b4dbfd1a7cc1fa85ed544129409021817fcd54d75ac99448`
- SDK image SHA-256:
  `4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a`

The final M4 layout, PE source, runner, command wrapper, compiled tree, host
record, and test hashes do not yet exist. A fail-closed
`PRE_RUN_ARTIFACTS.sha256` manifest must bind them immediately before the
first retained timing. The manifest and this preregistration will be copied
into every retained result directory.

For historical anchoring, the accepted exact M3 sources are:

- layout:
  `8cd3cbf429f01ad1e18a3a1a77fa3d3db1f8ce04923096cb8af88b53e2b2cd7d`
- PE:
  `f4b3249160f4cee085984d2e686241336e57e21936d1f073ebbb2bc5753e3c89`
- runner:
  `bced679add2778992e85c0fd46c6383faeaa5f0a4976fd2932076efd34abc9bc`

## Arms

The primary arms must be compiled into one image and share all code except
the compile-time/runtime schedule data selected by the arm:

- **P (packed exact):** every owner is propagated across the full owner row
  and every owner row is propagated across all six vertical links;
- **S (packed sparse):** use the frozen M4 horizontal bounds and vertical
  masks.

Both arms pack all selected S values followed by all selected T values into
one contiguous `2*k`-word vertical operation, use the same 14 horizontal and
six vertical stages, and call the same ordered-f32 SpMV.

The accepted legacy M3 exact result, 6,888 corrected exchange cycles, is
context only. It is not substituted for the same-image P control.

## Prospective hypotheses

### Primary

Let `C_S,r` and `C_P,r` be corrected exchange-only cycles in retained fresh
replication `r`. Define:

```text
D_r = C_S,r - C_P,r
D_med = median_r(D_r)
```

Support for the directional primary hypothesis requires `D_med < 0` and
`D_r < 0` in every retained matched replication.

### Secondary

- S reduces source-derived payload word-hops from 21,840 to 12,576
  (42.4176%); this is a topology fact, not a measured endpoint.
- S reduces proposed packed DSR operations from 2,100 to 2,017 (3.9524%),
  provided the compiled source performs exactly one `2*k` move per nonempty
  vertical mask.
- Total exchange-plus-SpMV cycles use the same signed paired difference as
  the primary endpoint.
- Per-stage timestamp diagnostics, if implemented before the pre-run
  manifest is frozen, are descriptive and not additional hypotheses.

### Progression threshold

Correctness is mandatory. Full-PCG integration is authorized only if:

1. `D_med < 0` with all retained `D_r < 0`; and
2. median total exchange-plus-SpMV cycles for S are no greater than P.

A five-percent or larger exchange reduction is considered a strong CHO105
effect. A smaller positive result remains a mechanism result and requires a
predeclared scale study before a performance claim.

## Qualification before timing

The timer-free qualification must pass:

1. all host schedule tests, including the corruption test;
2. WSE-3 compilation under the bound SDK image;
3. exact status/path counters for 14 horizontal and six vertical stages;
4. raw-bit validation of every one of 22,050 sparse-vector slots per arm;
5. raw `+0.0` in every slot predicted absent for S;
6. all ELL-required values present;
7. bitwise local `Ap` equality to the independent ordered-f32 host oracle;
8. bitwise local `Ap` equality between P and S;
9. finite exchanged inputs and outputs;
10. no mask overflow, zero-length move, unexpected task path, or buffer
    overflow.

Failed qualification invalidates timing. Timing may start only in a fresh
result directory after the pre-run manifest is frozen.

## Retained execution

- Compile one image.
- Use four fresh simulator processes in fixed counterbalanced order:
  `P, S, S, P`.
- Each process performs synchronization, one untimed status/reset check, and
  exactly one retained invocation of its assigned arm.
- Instruction tracing is suppressed for all arms.
- The same host, SDK image, compiled tree, runtime options, and input arrays
  are used.
- Other host workloads are allowed only if simulator-reported cycle counts
  remain deterministic; wall-clock runtime is never an endpoint.
- No warm process is reused across retained replications.

## Inclusion and exclusion

A retained invocation is included only if all provenance, status, payload,
independent-oracle, and timestamp checks pass.

Infrastructure failures before a valid device status—SSH loss, simulator
launch failure, missing artifact, or incomplete output—are rerun in a new
directory and reported in the run ledger. There is no statistical outlier
removal. A scientifically valid but slow run is retained. A source,
configuration, or validator change requires an append-only amendment and new
compiled/result directories; earlier runs are never overwritten.

## Interpretation

- **S correct and faster:** proceed to one-update PCG integration.
- **S correct and tied/slower:** retain and report the negative result; next
  test task granularity, packing cost, or graph mapping under a new
  preregistration.
- **S incorrect:** stop; no timing interpretation.

No Gate F0 outcome alone supports a general scale, physical WSE-3, energy, or
end-to-end chemistry speedup claim.
