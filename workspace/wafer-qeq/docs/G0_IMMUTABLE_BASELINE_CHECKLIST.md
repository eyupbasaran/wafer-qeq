# WaferQEq G0 immutable-baseline checklist

Status: **blocked on owner-supplied repository identity and release choices**.

No compiler, Fabric Simulator, optimization calibration, or scientific result
may be treated as authoritative until this checklist is complete. Development
source work and host-only tests may continue.

## Owner decisions and inputs

- [ ] Select the root project-code license with the project owner or
      institution. This does not by itself clear third-party source, chemistry
      data, compiler output, or SDK evidence for redistribution.
- [ ] Supply the real Git author name and email to use for the baseline.
- [ ] Supply or create the intended private/public Git remote.
- [ ] Identify the owner/PI, institution, and contact for a physical WSE-3
      allocation request.

Do not invent these values and do not use a placeholder identity.

## Repository baseline

- [ ] Resolve or quarantine every release blocker recorded in
      `THIRD_PARTY.json`.
- [ ] Keep the existing mixed `dist/` bundle excluded.
- [ ] Keep restricted CHO105 payloads and compiler-generated SDK artifacts out
      of a source release unless their separate review explicitly permits
      redistribution.
- [ ] Run the full host test suite and Ruff from a clean worktree.
- [ ] Review the complete staged file inventory.
- [ ] Create the first real commit with the supplied author identity.
- [ ] Record the commit object ID and confirm all experiment-bound source,
      auditor, runtime, preregistration, and test files are tracked and clean.
- [ ] Create a signed or otherwise owner-approved annotated G0 tag.
- [ ] Push the exact commit and tag to the selected remote.
- [ ] Retain an external timestamp or immutable remote record for the commit
      and tag.

## Evidence binding

Every later receipt must record:

- the exact clean Git commit and G0 tag;
- the source-closure and experiment-manifest hashes;
- exact SDK SIF, launcher, compiler, runtime-module, and version identities;
- exact command argv, environment policy, process result, and complete
  compiler/runtime tree inventories; and
- an explicit classification separating development observations, untimed
  correctness evidence, simulator timing evidence, and physical-WSE evidence.

If any bound source changes, create a new clean commit and evidence generation
before rerunning the affected gate. Never overwrite or silently reuse an
earlier evidence directory.
