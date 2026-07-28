# Experiment 016: generic CSL backend causal-line kill test

Status: **host-verified source candidate only**. This directory now contains a
generic CSL implementation candidate, but it has not been accepted by `cslc`,
does not provide a trusted WSE-3 image, and cannot launch Fabric Simulator.
The final focused structural check on 2026-07-26 passed 40 tests and Ruff; no
compiler or simulator process was invoked.

The purpose of this slice is to kill an invalid backend design before device
work starts. It lowers one minimal causal schedule into the exact local facts a
generic PE interpreter will need:

```text
stage 0                 global barrier                 stage 1
PE 0 resident -> PE 1 transit          PE 1 transit -> PE 2 terminal
```

The value is two `u32` words. PE 1's transit slot, PE 1's stage-one send
buffer, and PE 2's terminal slot all begin with fixed poison values. Therefore,
the host replay cannot pass by preloading the intermediate send. Stage one can
pack the correct payload only after stage zero has deposited it and every PE
has crossed the first barrier.

## Host ABI

Every wire field is one little-endian `u32`. The canonical table order is:

1. 16-word program header;
2. 6-word record for every stage;
3. 9-word sender action records;
4. 9-word receiver action records;
5. 5-word sender lane-copy records; and
6. 5-word receiver lane-copy records.

Every logical transfer has a sender action and a receiver action with one
shared operation token. A lane names the packed-buffer offset, local arena
offset, value identity, width, and resident/transit/terminal storage kind.
Every PE carries every stage explicitly. A no-op is represented by a zero
action count, not by an omitted stage.

The generic `verify_device_program` entry point rejects mismatched endpoints
or directions, missing payload lanes,
out-of-bounds or non-DSD-sized fields, overlapping regions, preseeded transit
or terminal storage, omitted stage participation, and forwarding from a
poisoned local region without a strictly earlier receive. That entry point
proves structural consistency only: a caller-supplied program and matching
caller-supplied logical contract are not scientific authority.

`verify_causal_line_program` uses an independent semantic oracle for the
frozen rank-0 to rank-1 to rank-2 experiment and requires the checked-in full
SHA-256 authority digest. The 128-bit runtime tag is derived from that full
digest, which covers every program table, arena fact, initial word, limit, and
logical-contract binding. The frozen two-word payload is pairwise distinct
and forbidden from colliding with any poison sentinel. Emission and
causal-line replay use only this authoritative entry point. Regressions show
that a structurally valid, retagged one-hop program with a co-mutated contract
and any poison-colliding fixture remain rejected.

`replay.py` retains a structural generic replay for backend development and a
separate authoritative causal-line replay. Both perform deterministic pack,
transfer, unpack, and global-barrier steps, preserve the arena after every
barrier, and record the complete per-PE event sequence.

## Next qualification step

`layout.csl` and `pe.csl` now provide the first `3 x 1` source candidate with
fixed exported arrays, runtime east/west DSD dispatch, the Experiment006
resource split, and a vendored all-PE barrier after each stage. The deterministic
emitter and disabled wrapper define exact uploads and readbacks. See
`CSL_COMPILE_CANDIDATE.md` for the contract and unresolved syntax/resource
questions.

Before any launch or timed work, this implementation must pass a fresh SDK
2.10 compile and trusted artifact audit, then exact H2D/D2H descriptor
readback, the untimed poison line, and exact status and event-trace readback.
The current source candidate is not device or performance evidence.

The first compile is itself gated by G0 and a checked-in observation-only
Linux containment supervisor. It is nonpromotable discovery input used to
freeze the real compiler/helper schemas before two fresh qualifying compiles.
See `B0_EXECUTABLE_READINESS_AND_RUNBOOK_2026-07-26.md` for the exact
dependency order and kill conditions.

The current host-side safety slice consists of
`observation_supervisor.py`, `observe_compile_v2.py`,
`checker_tcb_v1.py`, `checker_tcb_v1.json`, `isolation_handoff_v2.py`,
`isolation_contract_v2.json`, and the disabled
`isolation_launcher_linux.c`/build manifest. The v2 contract is an exact
unqualified requirements model, not runtime proof; the native main returns
the fixed disabled status before reading caller state. The supervisor now
rejects legacy v1 Boolean contracts and is protected by independent
invocation, FD-custody, and runtime-proof gates, all false. The importer
always emits execution-, timing-, simulator-, and WSE-ineligible
observations.

The source-only Ubuntu unit lane can prove exact parsing, hash chaining,
fixed FD roles, toxic-environment rejection, and that the disabled C binary
is inert. It cannot prove namespaces, mounts, cgroups, egress denial,
immutable same-UID custody, Apptainer/SIF behavior, or cleanup. Those require
the disposable-host qualification and per-run attestation specified in
`docs/compiler/EXP016_EXTERNAL_ISOLATION_LAUNCHER_DESIGN_2026-07-26.md`
before the first observation compile.

`audit_compile.py` and `runtime_untimed.py` now implement a fail-closed
compiler-audit candidate and an injected development adapter. Production
authorization is intentionally hard-disabled until the first real
Experiment016 compiler output closes the remaining helper-ELF, route-table,
version, and generated-lineage contracts. See
`G1_AUDIT_RUNTIME_PROTOCOL.md`; passing the injected-adapter tests is not
Fabric Simulator evidence.
