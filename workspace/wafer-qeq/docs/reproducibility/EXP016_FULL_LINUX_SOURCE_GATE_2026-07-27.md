# Experiment016 exact full-Linux source gate

Date: 2026-07-27  
Classification: development source engineering only  
Decision: source contract implemented; Ubuntu execution remains unverified

## Purpose

The earlier source workflow enforced zero skips for the focused
supervisor/importer and disabled-launcher slices, while the repository-wide
`source-full` contract rejected failures and errors but did not reject
unexpected skips. That was weaker than Experiment016 Gate 0's requirement
that every applicable POSIX and symlink test execute.

The new `experiment016-full-linux` contract covers every current
non-artifact Experiment016 test in eleven explicitly named files. It excludes
the external-artifact test through `-m "not artifact_required"` and
prospectively deselects exactly two tests whose subject is non-POSIX
fail-closed behavior:

- `tests/test_experiment016_observation_supervisor.py::test_supervisor_is_explicitly_unrunnable_on_non_posix`;
- `tests/test_experiment016_runtime_production.py::test_supervisor_is_explicitly_posix_only`.

Every remaining Linux node must pass. Failures, errors, skips, missing nodes,
extra nodes, renamed nodes, and duplicate nodes fail the contract.

## Frozen node identity

The selected node ledger has:

```text
expected_tests=262
expected_passed=262
expected_failures=0
expected_errors=0
expected_skipped=0
pass_node_ids_sha256=566df09bea4a74dbbb3c1eeeb3078766b0d4df9aa4d293ae3bde24a6f2225537
```

The digest is SHA-256 over the lexicographically sorted JUnit
`classname::name` values, each followed by LF. The checker also rejects
duplicates before accepting the digest.

## Current source identities

| File | SHA-256 |
| --- | --- |
| `.github/workflows/python.yml` | `83f2fa256f8bf96f2572ba1058873c89331436efb872dfd10625eff2f01f6d25` |
| `tools/ci_artifact_contract.py` | `a88bd1c4365877d7478e3faade0c59059a10c5fb43db0fd33a9759e98fab5177` |
| `tests/test_ci_artifact_contract.py` | `ce7088120e21e54922322c4d22d89c282e0517b106d7fb387bdd1bd50347fd41` |
| `tests/test_ci_supply_chain.py` | `cfa43a21a99ffc88a248cb8387fb86f3591aedbc3694be9b945c7bafdb8484c1` |

## Local verification

The exact selected Experiment016 suite on Windows produced:

```text
243 passed, 19 explicit POSIX/Linux capability skips, 3 deselected
```

The 262 collected JUnit node names reproduced the frozen digest exactly.
Focused CI-contract and supply-chain tests passed with one expected Windows
symlink-privilege skip. Ruff lint passed. The source-only Linux result is not
yet qualified: the Ubuntu job must produce all 262 passes with zero skips and
then pass the independent JUnit contract.

## Claim boundary

This gate invokes no Cerebras compiler, SDK launcher, Apptainer instance,
Fabric Simulator, WSE endpoint, or chemistry experiment. The only native
build is the permanently disabled C17 launcher unit whose executable returns
status 78 and is deleted after the test. Every execution, compiler trust,
timing, production, simulator, and WSE gate remains false.
