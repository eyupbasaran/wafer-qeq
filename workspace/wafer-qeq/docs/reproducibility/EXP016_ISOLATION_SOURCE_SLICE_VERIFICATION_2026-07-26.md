# Experiment016 disabled isolation source-slice verification

Date: 2026-07-26  
Classification: development source engineering only  
Decision: source slice passes locally; Linux containment remains unqualified

## Outcome

Experiment016 now has one coherent version-2, fail-closed source boundary:

- a strict canonical development contract and byte-only parser;
- exact descriptor roles 3 through 9;
- a request-bound `READY -> GO -> TERMINAL` SHA-256 chain restricted to an
  inert probe;
- literal-environment construction and toxic host-environment rejection;
- a Linux C17 launcher skeleton whose unconditional `main(void)` returns
  status 78 before reading caller state or invoking an operation;
- a deterministic, explicitly non-authoritative system-`cc` build manifest;
- a supervisor that rejects legacy v1 Boolean contracts and has a third,
  independent runtime-proof gate; and
- a dedicated Ubuntu CI contract that pins all 16 real unit nodes and rejects
  any missing, duplicate, failed, errored, or skipped node.

Every compile, launch, trust, timing, production, simulator, and WSE gate is
still false or null. No compiler, Apptainer instance, Fabric Simulator, WSE
endpoint, or remote host was invoked while producing this record.

## Exact source identities

| File | SHA-256 |
| --- | --- |
| `.github/workflows/python.yml` | `6836992688501c4f9955af4d05594fe8ed8aee4162b2559dbe1e4dfc462f8a23` |
| `experiments/016_generic_csl_backend/isolation_handoff_v2.py` | `2e05a7f25892342554c38267e2ff3fb56e838faa58c44da01f84e11d16c257a2` |
| `experiments/016_generic_csl_backend/isolation_contract_v2.json` | `e6d790a9eb7aabe0e34bb0f5b73ff60ba57aa9467e0bdcebab0612f4fec5b865` |
| `experiments/016_generic_csl_backend/isolation_launcher_linux.c` | `0679e36116559ec0a1169c10637a2601ba18315271f6af3d1c20af3b65ec8e10` |
| `experiments/016_generic_csl_backend/isolation_launcher_linux.build.json` | `5b4b09b440b201dc2ec364494f46b5091c98c26219069fdcc17506980353f2c4` |
| `experiments/016_generic_csl_backend/observation_supervisor.py` | `36272eef8d69d2e3e89c2de1fa710e2e0e1b2dee2ab587d4a3eb2a22edc1bc86` |
| `tests/test_experiment016_isolation_handoff_v2.py` | `2894afee13a7577a1de044deaaf812bb9b0a70e0f92bd2a48fcc148c8ab16d19` |
| `tests/test_experiment016_isolation_launcher_linux.py` | `692bf9e24a234fbc1f8e380eecfc2789c835abaf250d164e92cb0bbba78faa69` |
| `tests/test_experiment016_observation_supervisor.py` | `33be617e11061fed36ec277efbf4c2151619a21af77488a97ae4e9ead21323b8` |
| `tools/ci_artifact_contract.py` | `f11d854cc1510332713426312bba7c9d35129a9ab6f5f14abe01df4a6fd1ea7e` |
| `tests/test_ci_artifact_contract.py` | `18f47a230fad3e855fc9a130f5ea21a46bd0eda1eb1635e08c779d1e843fa72b` |
| `tests/test_ci_supply_chain.py` | `e62a32fa37e7ac770fb42848cd473a6fccf9b695d7646739c1d1e757a368bb25` |

The reviewed mechanism design is
`docs/compiler/EXP016_EXTERNAL_ISOLATION_LAUNCHER_DESIGN_2026-07-26.md`,
SHA-256
`1e66661fa7e6fadfb01fcc7a57b3dbe8c26e4d2b1dcd4199004e16bd7b0c2392`.

## Verification performed

Focused containment, supervisor, importer, and CI closure:

```text
68 passed, 15 skipped
```

All focused skips were Windows/POSIX capability skips. The actual Ubuntu job
requires zero skips and has not yet run.

Complete repository suite after the CI supply-chain job-count contract was
updated from four to five exact jobs:

```text
1210 passed, 25 skipped in 150.00s
```

All 25 skips were explicit Windows capability skips. Repository-wide Ruff,
acceptance-critical format checks, and independent workflow-YAML parsing
passed.

Post-verification release audit:

```text
ephemeral_or_developer_machine_hit_count=0
high_confidence_secret_file_count=0
credential_or_sif_file_count=0
patch_or_replacement_helper_count=0
cache_directory_count=0
retained_launcher_or_exe_count=0
```

## What this evidence does not prove

Passing the source slice does not prove:

- namespace creation or identity separation;
- recursive-private or read-only mounts;
- immutable custody against another same-UID host process;
- worker birth inside a delegated cgroup v2 leaf;
- memory/PID containment or `populated 0` cleanup;
- active IPv4/IPv6/DNS/raw-socket egress denial;
- FD-pinned execution of the production launcher, Apptainer, or its complete
  interpreter/library/helper/configuration closure;
- direct in-SIF Python and CSLC paths;
- SDK SIF behavior;
- compiler correctness, Fabric Simulator behavior, timing, or WSE behavior;
  or
- scientific or publication evidence.

Those properties require a disposable Linux host, inert-probe adversarial
qualification, independently reconstructed raw-kernel evidence, and a
separate per-run attestation.

## Remaining entry blockers

G0 is still absent:

```text
git_head_present=false
git_remote_count=0
root_license_count=0
```

After G0, the required order is:

1. run the exact 16-node isolation job and complete source suite on Ubuntu
   with zero skips;
2. inspect the installed SDK wrappers and full Apptainer execution closure
   without invoking the compiler;
3. establish root-owned immutable source/SDK custody and delegated cgroup v2;
4. implement and qualify the native isolation path with inert probes only;
5. retain and independently reconstruct the host-qualification receipt; and
6. only in a later reviewed source state consider one nonpromotable,
   compile-only observation.
## Prospective source-gate correction

On 2026-07-27, before G0 or any compiler/simulator run, the workflow,
CI-contract checker, and their tests were extended with the exact
`experiment016-full-linux` 262-node zero-skip contract. The source identities
for those changed files in the 2026-07-26 table above are historical and are
superseded by
`EXP016_FULL_LINUX_SOURCE_GATE_2026-07-27.md`. The disabled launcher,
handoff, supervisor, and every activation/eligibility boundary remain
unchanged.