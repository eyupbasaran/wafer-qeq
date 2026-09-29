# M4 run-002 Python-isolation semantics erratum

**Status: compiler-free governance repair record; grants no execution authority**

**Document date:** 2026-08-17

## Scope

This erratum closes the single consumed Q4 attempt-003 invocation and corrects
the replay-verifier isolation contract for a future, separately authorized
qualification. It does not activate Amendment 3, authorize another qualifier
invocation, create a run-002 claim, or authorize compilation, materialization,
Fabric Simulator or Cerebras runtime execution, timing, outcome access, or
physical WSE-3 execution.

No CSL, scientific arm, P/S order, endpoint, statistic, correctness rule, or
strong-effect threshold changes here. All attempt-003 package, ROOT, SCRATCH,
EVIDENCE, and log state remains terminal and preserved.

## What attempt-003 established

The frozen qualifier started the exact G5 attempt-002 closure verifier through
the authenticated `cs_python` launcher with Python flags `-I -B`. The launcher
started container-hosted Python, but no Cerebras simulator or runtime. Python
isolated mode ignored `PYTHONPATH` for interpreter path configuration while
leaving that variable visible through `os.environ`. The G5 verifier rejected
mere presence of `PYTHONPATH` before loading the closure and exited one.

The failure is an orchestration-policy mismatch, not a failed validation of
the attempt-002 closure: that closure was never loaded. The qualifier stopped
before the unbound-control creation, mount probe, focused tests, run-001
failure replay, host-only oracle, inactive gate, or Q4 builder. No Q4 record,
run-002 claim, or run-002 result root was created.

Attempt-003 is consumed and terminal. Its canonical closure is
`provenance/m4/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json`,
17,802 bytes, SHA-256
`68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1`.

## Corrected isolation semantics

A replay verifier launched with exact isolated and no-bytecode flags must
require `isolated=1`, `ignore_environment=1`, `no_user_site=1`, and
`dont_write_bytecode=true`. Under that complete contract, ambient
`PYTHONPATH` is non-influential and may remain observable. The verifier must
not delete, overwrite, or conceal it. `PYTHONHOME`, `PYTHONSTARTUP`,
`PYTHONINSPECT`, and `PYTHONUSERBASE` remain rejected by the bounded verifier
policy.

The corrected attempt-002 replay verifier is a new v2 file. It authenticates
and executes the exact unchanged G5 verifier bytes, requires the corrected CLI
contract, and preserves the same exact closure-verification result. The old G5
verifier remains byte-immutable so the attempt-003 failure closure continues
to identify what actually ran.

## Q4 v3 recovery boundary

G5's exact Q4 v2 schema cannot represent the consumed attempt-003 failure or
the corrected replay verifier. A prospective Q4 v3 record must bind both
attempt-002 verifier versions, the attempt-003 closure and verifier, and this
erratum. Its qualification ledger must retain successful, exact replays for
both consumed Q4 failures. It must use fresh attempt-004 namespaces and must
not reuse, rename, overwrite, delete, or reinterpret prior attempt state.

The G6 candidate and any later Q4 v3 record confer no campaign authority.
Compilation or simulator/runtime execution still requires a separate active
Amendment 3 receipt after a successful qualification custody commit.

<!-- CONTRACT:BEGIN -->
```json
{
  "schema": "waferqeq.m4-run002-python-isolation-semantics-erratum-v1",
  "version": 1,
  "document_date_utc": "2026-08-17",
  "status": "compiler-free-governance-repair-no-authority",
  "authority": {
    "amendment_3_activated": false,
    "automatic_retry_authorized": false,
    "compiler_authorized": false,
    "fabric_simulator_or_runtime_authorized": false,
    "materialization_authorized": false,
    "overwrite_delete_or_reuse_authorized": false,
    "physical_wse3_authorized": false,
    "qualifier_invocation_authorized": false,
    "run002_claim_authorized": false,
    "run002_wrapper_execution_authorized": false,
    "timing_or_outcome_access_authorized": false
  },
  "predecessor": {
    "g5_commit": "98b8805bd69ecd588287b9cb98d563383a1f245a",
    "g5_tree": "7b096ef2904522d476e3915596ff01a39fa736ba",
    "scientific_bytes_changed_by_erratum": false
  },
  "q4_attempt003": {
    "closure": {
      "bytes": 17802,
      "path": "provenance/m4/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
      "sha256": "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1"
    },
    "failure_class": "container-python-environment-custody-mismatch",
    "failure_stage": "q4-attempt002-failure-replay",
    "attempt002_closure_loaded": false,
    "container_hosted_python_started": true,
    "qualification_record_created": false,
    "run002_claim_created": false,
    "status": "consumed-terminal-compiler-free-attempt002-replay-isolation-failure"
  },
  "historical_g5_verifier": {
    "bytes": 33541,
    "path": "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py",
    "preserved_unchanged": true,
    "sha256": "a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e"
  },
  "corrected_verifiers": {
    "attempt002_replay_v2": {
      "bytes": 6400,
      "path": "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
      "sha256": "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e",
      "exact_v1_result_preserved": true
    },
    "attempt003_failure_closure_verifier": {
      "bytes": 16408,
      "path": "tools/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
      "sha256": "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0"
    }
  },
  "corrected_isolation_contract": {
    "required_flags": {
      "dont_write_bytecode": true,
      "ignore_environment": 1,
      "isolated": 1,
      "no_user_site": 1
    },
    "pythonpath": {
      "allowed_only_under_required_flags": true,
      "environment_scrubbed": false,
      "ignored_for_interpreter_path_configuration": true,
      "may_remain_visible_in_os_environ": true
    },
    "still_rejected_environment_variables": [
      "PYTHONHOME",
      "PYTHONSTARTUP",
      "PYTHONINSPECT",
      "PYTHONUSERBASE"
    ]
  },
  "prospective_q4_v3": {
    "path": "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v3.json",
    "schema": "waferqeq.m4-sparse-multicast-run002-preactivation-qualification",
    "version": 3,
    "required_status": "compiler-free-run002-preactivation-passed",
    "required_failure_replays": [
      "q4_attempt002_failure_closure_replay",
      "q4_attempt003_failure_closure_replay"
    ],
    "fresh_attempt004_namespaces_required": true,
    "authority_granted_by_identity": false,
    "bytes": null,
    "sha256": null
  },
  "scientific_contract_changed": false,
  "claim_boundary": "Compiler-free correction of Python-isolation and consumed-failure custody only; no qualifier invocation, retry, compilation, simulator/runtime execution, timing, outcome access, run-002 claim, wrapper execution, overwrite, scope expansion, or physical WSE-3 authority."
}
```
<!-- CONTRACT:END -->
