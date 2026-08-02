# Experiment016 B0 executable-readiness runbook

Date: 2026-07-26

Status: **NO-GO for a qualifying compile, audit, materialization, or
readback**. Development-only engineering is allowed. No compiler or simulator
was invoked while producing this record.

This runbook translates the B0 requirements in the acceptance-critical path
into the next executable implementation sequence. It does not activate B0,
change either production gate, or authorize timing.

## Current decision

The current source is not end-to-end B0-executable:

- the repository has no immutable G0 commit or tag;
- `compile_development.py` is a bounded observation wrapper, not an OS
  containment boundary;
- the installed Apptainer helper/runtime closure and the direct in-SIF
  Python/CSLC command have not been inspected or frozen;
- the source and SDK candidates are not yet in a root-owned immutable custody
  snapshot that another same-UID process cannot mutate;
- `compiler_facts_v2.py` is hardened but has no CLI and is not connected to
  the authorization path;
- `audit_compile.py` production authorization remains hard-disabled and its
  first-generation parser must not be enabled by changing the Boolean;
- generated-support lineage is intentionally unfrozen;
- the real same-child audit/materialize/readback implementation is absent;
- the only production child outcome is a fail-closed diagnostic; and
- the current CSL fixture is a fixed three-PE east/west line, not the required
  generic line/branch/congestion/chemistry backend.

The first real compile is therefore an **observation compile**. It may discover
compiler output structure, but it is never retrospectively promotable to
qualifying evidence.

## Frozen source facts

The host-only source audit found:

| Object | SHA-256 or exact fact |
| --- | --- |
| 13-file frozen construction closure | `5fc10f771e0b73b549f525344728df0a826fda055805041975f5b3eb5956a919` |
| Frozen line image | `363652048897ee769d4e3e4b6872e4041db65a855f44d60c5430ab8a627bf41a` |
| Package manifest | `0ae930842692a605de62a9232d40fc782265d8e2d2bb23b32d19561118dc1b0f` |
| Compile request | `79d507027842d9da1b563fdff8a4e7538b10a4028fd15cdbb8754d6a0bfb937d` |
| Device program | `f1a6ad00add251bba20ec4cab7a9f14feaec12d7eda97e6682e88b9d8f05df7a` |
| Static line plan | 2 uploads, 2 upload readbacks, 2 launches, 3 validation readbacks, 4 final readbacks, 1 unconditional stop |

**Prospective development correction (2026-07-26, before G0 or any U0
run):** `run_line.py` `a296fc387caa9801cc88c06e76a9e3c0e07a0cf6cca49fa99942a9ad770db53f`
omitted the final unchanged-program readback. The corrected candidate
`340dceaff1fd4851f0d391f6886eaa4b41e7f58fe88702691dd1fac669b46a8a`
exposes the exact ordered 14-operation U0 transaction, including the fourth
final `program` readback and unconditional `stop`. Both independent source
allowlists bind the new digest; the 13-file closure is now
`5fc10f771e0b73b549f525344728df0a826fda055805041975f5b3eb5956a919`.
The package-manifest, line-image, and device-program identities are unchanged.
Any receipt for the old host closure remains development-only and stale. This
correction activates no protocol, changes no production gate, and reclassifies
no prior observation or evidence.

## Gate 0: immutable and Linux-clean source

**Superseding prospective correction (2026-07-28, before D0):** G0 now exists
as private tag `private-g0-source-v2` at commit
`a29d94637e2e4cab3c217ad6f28db26f588dde14`. The G1 simulator trust-boundary
amendment narrows this runbook's hostile-same-UID profile to a trusted-operator,
non-hostile dedicated-VM scientific reproducibility profile. The stronger
profile remains unqualified; this correction does not activate any compiler,
simulator, timing, or WSE authorization.

G1-S is governed by
`provenance/g1/exp016-g1-linux-source-gate-v2.json`, the tag-only dedicated
workflow, and its runner-owned command. It binds CPython 3.12.3, the exact
hash-locked Linux dependency files, all nineteen current Experiment016 test
files, the two non-POSIX fail-closed deselections, and a zero-skip Linux
testcase ledger. The runner, not a caller, owns the fresh JUnit path and
captures the actual pytest return code. The ledger count and digest must be
minted by an outcome-free collection on the pinned Linux environment and
frozen before the qualifying run; the obsolete eleven-file/262-node ledger
must never be reused.

On the Linux execution host, the dedicated gate additionally requires a clean
immutable tag descended from G0, exact source-inventory equivalence, every
POSIX process-group and symlink test to execute rather than skip, and a
terminal receipt even on failure. Until that contract, ledger, workflow, and
receipt are frozen and independently verified, G1-S remains NO-GO and D0 must
not start.

The expected SDK-custody candidates are:

| Object | Candidate identity requiring same-host verification |
| --- | --- |
| SDK SIF | `/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif`, 3,456,897,024 bytes, SHA-256 `4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a` |
| `cslc` | 413 bytes, SHA-256 `e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3` |
| `cslc-version-probe` | Not frozen: a dedicated host executable must enter the pinned SIF and exec the exact in-SIF driver; it must be distinct from `cslc` |
| in-SIF `cslc-driver` | `/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver`; byte identity still requires same-host qualification |
| `cs_python` | 881 bytes, SHA-256 `62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6` |
| Version output | exact stdout `CSL version 2.10 (Cerebras SDK)\n`, empty stderr |

The SDK directory must contain exactly one regular SIF. The SIF and launchers
must not be symlinks. These pathname facts are necessary but insufficient:
the admitted source, SIF, launcher, interpreter, loader, libraries, Apptainer
helpers, and configuration closure must be copied to root-owned non-user-
writable custody or protected by a separately qualified immutable mechanism.

## Gate 1: implement the observation-only Linux supervisor

Do not invoke `compile_development.py` bare. Its process-group and stream
bounds do not provide network, filesystem, interpreter, or SDK containment.

`observation_supervisor.py` now implements the non-executing Python control
plane and is protected by independent invocation, FD-custody, and runtime-
proof gates, all false. It does not claim that Python process controls prove
Linux isolation. Before any gate can be reviewed for activation, a separate
authenticated Linux launcher must be checked in and independently tested. The
reviewed three-layer design
(static profile, disposable-host qualification, and per-run attestation) is
specified in
`docs/compiler/EXP016_EXTERNAL_ISOLATION_LAUNCHER_DESIGN_2026-07-26.md`.
Static contract booleans are requirements, not runtime proof.

The development source now includes an exact unqualified v2 contract/parser,
a hash-chained inert-probe control model, a native C17 main that returns the
fixed disabled status before reading caller state, and a separate Ubuntu unit
job that requires all 16 named tests with zero skips. The supervisor rejects
the legacy v1 Boolean contract. This closes only the reviewable source model:
the Ubuntu job has not yet run, all operation gates remain false, and no
namespace, mount, cgroup, egress, immutable-custody, Apptainer, SIF, or cleanup
claim is qualified.

The external launcher must provide and attest:

- network-namespace isolation and denied egress;
- private user, mount, and PID namespaces plus `no_new_privileges`;
- an immutable source snapshot, read-only SDK closure, and campaign-only
  host-backed writable mount;
- birth of the worker in exact whole-campaign cgroup-v2 memory and PID limits,
  with pidfd custody and `populated 0` cleanup proof;
- a READY/GO/TERMINAL protocol whose raw kernel facts are independently
  checked before the compiler can start; and
- the complete Apptainer/SIF/launcher/interpreter/loader/library/helper/config
  closure plus the exact direct in-SIF Python/CSLC command.

The checked-in Python supervisor must independently provide and validate:

- a literal environment allowlist;
- exact authenticated isolation-contract bytes;
- PID, memory, file-size, stream, and total-scientific-deadline limits;
- a separate cleanup-only reserve that cannot extend the scientific deadline;
- fresh private workspace, claim, and lock roots with no-follow,
  descriptor-relative custody;
- one-shot campaign claims and cooperative simulator/compiler locking;
- process-group TERM/KILL cleanup as defense in depth, while the external
  launcher's cgroup and pidfd path proves whole-tree cleanup;
- a canonical request-bound diagnostic; and
- hard-coded `development-observation-only`, execution-ineligible, and
  timing-ineligible classifications.

The combined launcher/supervisor must refuse to create a campaign if another
compiler or simulator campaign owns the cooperative host lock. Changing any
single activation constant or registration alone must remain insufficient to
execute anything.

## Gate 2: first observation compile

There is intentionally no runnable command yet. Do not use
`python -m experiments.016_generic_csl_backend.compile_development`: it
executes the package `__init__.py`, and the host `cslc`/`cs_python` scripts
likely create an unsupported nested Apptainer path.

After G0 and disposable-host qualification, freeze one direct invocation:
fd-pinned Apptainer, exact SIF, exact in-image Python and CSLC paths, a
direct-file observation entry point from the immutable source snapshot, and
one fresh campaign mount. The complete outer and in-image argv, setup
deadline, child deadline, cleanup reserve, cgroup values, environment, mount
table, and FD roles must be static profile members rather than caller inputs.

The only advancing wrapper outcome is:

```json
{
  "outcome": "compile-succeeded-development-only",
  "wrapper_exit_status": 0
}
```

Any other outcome stops the line. Even success must retain:

```text
compiler_trusted=false
independently_audited=false
execution_eligible=false
timing_eligible=false
simulator_launch_authorized=false
wse_launch_authorized=false
```

The source package must contain the canonical manifest, request, line image,
CSL, vendored Apache source/notice, three rank images with exact binary
oracles, and one nonempty compiler-produced `out/` tree. The pristine compile
tree must contain no `generated/`.

## Gate 3: observation importer and checker TCB

Add a CLI that treats the complete observation as hostile input and invokes
only `compiler_facts_v2.py`. It must independently record:

The development implementation is now checked in as
`observe_compile_v2.py`, `checker_tcb_v1.py`, and
`checker_tcb_v1.json`. Its only supported profile is direct-file invocation;
package `__init__.py` is outside that runtime path. It rejects linked,
oversized, unlisted, duplicate, malformed, or authority-declaring input and
reconstructs the complete retained TCB manifest from current source bytes.
It still records the checker as unreviewed/unfrozen and the run-tree identity
as nonauthoritative because private, quiescent, read-only namespace custody
must come from the external launcher. This closes a development safety slice,
not Gate 3's review, timestamp, real-schema, or activation requirements.

- bounded exact stdout and stderr;
- complete file/directory inventory with modes, sizes, and SHA-256;
- every program and east/west helper ELF;
- exact route-table envelope and rows;
- RPC IDs and image linkage;
- physical placement and logical mapping;
- task slots 14--20;
- colors, queues, route words, and DSR structural facts;
- allocated-section extent, PT_LOAD reservation extent, and conservative
  address-space extent as distinct fields; and
- the real compiler resource-report format if one exists.

Before a second compile, freeze:

- checker TCB manifest and source closure;
- dependency and prohibited-import ledger;
- executable-source-size report;
- exact output/helper schemas;
- exact stdout grammar;
- generated-support candidate contract; and
- a retained negative-mutation corpus over real observed outputs.

The observation receipt remains noneligible. Commit, tag, and externally
timestamp the reviewed checker state, then compile again from two fresh roots.

## Gate 4: connect the v2 facts to authorization

Do not enable `PRODUCTION_AUTHORIZATION_READY` by itself. Replace the
first-generation authority parser with the reviewed v2 path and require:

- exact program/helper/tree inventory;
- exact compiler stdout and route facts;
- full task set 14--20;
- RPC-to-image and physical-placement linkage;
- PT_LOAD-aware memory facts plus compiler-reported resource use;
- strict source/generated lineage;
- DSR and route semantics only to the level independently authenticated; and
- real-output mutations for every authorized fact.

An opaque process-local capability may be issued only after all checks pass.
No JSON or reconstructed Python object is launch authority.

## Gate 5: generated lineage and same-child U0

In one authenticated `cs_python` child, execute:

```text
pristine audit
-> initial materialization
-> generated-lineage audit
-> materialized-tree re-audit
-> zero-delta verification materialization
-> execution re-audit
-> exact untimed poison transaction
-> final zero-delta audit
-> stop
```

Initial materialization may add exactly:

```text
generated/MEMCPY_XY_ROUTES.elf
generated/coord.elf
generated/default.elf
```

Each isolated runtime directory may contain exactly:

```text
sim.log
sim_stats.json
simconfig.json
```

`sim_stats.json` may contain cycles. Hash and quarantine it without parsing in
B0. B1 must use fresh, prospectively frozen runs.

The exact U0 transaction is:

1. upload `program` (192 words);
2. upload poison-initialized `arena` (24 words);
3. read back unchanged `program` (192 words);
4. read back unchanged `arena` (24 words);
5. launch `reset_and_validate`;
6. read validation `status` (48 words);
7. read unchanged `program` (192 words);
8. read unchanged `arena` (24 words);
9. launch `run_program`;
10. read final `arena` (24 words);
11. read final `status` (48 words);
12. read final `trace` (384 words);
13. read unchanged final `program` (192 words);
14. always call `stop`.

The oracle payload is `(0x3F800001, 0xBF000003)`. Poison sentinels are:

| Class | Word |
| --- | --- |
| transit | `0xD15EA5E1` |
| terminal | `0xD15EA5E2` |
| buffer | `0xD15EA5E3` |
| unused | `0xD15EA5EF` |

All comparisons use exact package binary oracles. PE2's first two arena words
must change from terminal poison to the payload only through the two-hop relay.

Repeat the complete qualifying flow from a second fresh compile. Any
unregistered digest or fact difference fails unless an independently reviewed
normalization had already classified that field as benign.

## Required fixture progression

After the line passes, extend the same descriptor engine, checker, and receipt
path in this order:

1. north/south branch;
2. packed/congested traffic;
3. chemistry-derived CHO105; and
4. repeated sparse SpMV.

Do not add fixture-specific programs. B0 passes only when the generic engine
survives every frozen fixture with exact readback and worst-PE resource
accounting.

## Immediate implementation order

1. Check in the disabled v2 handoff/profile and native launcher skeleton; run
   their source-only Ubuntu unit lane with zero skips and all gates false.
2. Seal G0 and run the complete Linux no-skip suite.
3. Inspect the Apptainer execution closure, SDK wrappers, direct in-SIF
   command, user-namespace support, and delegated cgroup-v2 support without
   invoking the compiler or simulator.
4. Implement and adversarially qualify the authenticated launcher and
   fd-pinned path on a disposable host using only an inert probe.
5. Pin the independently reconstructed host-qualification receipt in a new
   reviewed source state; only then review the activation gates.
6. Reconcile the direct-file entry point, importer custody, checker TCB, and
   one-total-deadline protocol.
7. Perform the first nonpromotable observation compile.
8. Freeze exact real compiler/helper/generated facts in a new immutable state.
9. Integrate v2 facts into process-local authorization.
10. Close materialization lineage and the second zero-delta lifecycle.
11. Implement genuine same-child U0 plus fresh-compile comparison.
12. Qualify line, then branch, congestion, CHO105, and SpMV.
13. Freeze a separate B1 timing protocol; never reuse B0 cycle-bearing files.

## Kill conditions

Stop and retain a terminal failure tombstone for the corresponding one-shot
claim if:

- G0, same-host SDK custody, or Linux no-skip testing fails;
- the authenticated launcher cannot prove Linux containment or the supervisor
  cannot prove its custody and clean descendants;
- any compiler/helper/generated fact remains caller-declared;
- generated lineage is not exact and zero-delta on repetition;
- any readback, poison-causality, immutability, cleanup, or fresh-compile
  comparison fails;
- one generic backend cannot cover all registered fixtures; or
- B0 evidence is mixed with timing analysis.

Passing B0 supports only untimed functional conformance of a WSE-targeting,
compiler-generated descriptor engine under Fabric Simulator tooling. It does
not establish performance, scalability, chemistry utility, or physical WSE-3
behavior.
