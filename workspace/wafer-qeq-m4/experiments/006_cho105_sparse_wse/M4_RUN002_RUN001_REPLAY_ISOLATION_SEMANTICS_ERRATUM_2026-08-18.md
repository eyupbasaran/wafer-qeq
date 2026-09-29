# M4 run-002 run-001 replay isolation-semantics erratum

Date: 2026-08-18  
Status: compiler-free governance repair; non-authorizing  
Scope: consumed Q4 attempt-005 and a prospective fresh Q4 attempt-006

## Purpose

Q4 attempt-005 was a useful, terminal, compiler-free qualification attempt. Its
package, prelaunch custody, mount probe, containment evidence, focused test run,
and the three earlier Q4 failure-closure replays completed. The attempt then
stopped at `failure-replay` before the host-only oracle, inactive-gate replay,
Q4 record builder, wrapper, run-002 claim, compilation, simulator/runtime,
timing, or physical WSE-3 execution.

The terminal result exposed a governance-launcher mismatch rather than a
scientific or runtime defect. The frozen run-001 verifier v1 treats the mere
presence of `PYTHONPATH` as a failure even when the interpreter was launched
with `-I`. CPython's immutable flags report that `-I` also enabled environment
ignoring and user-site exclusion, so that variable could not participate in
module search. The container launcher legitimately leaves a `PYTHONPATH`
entry visible. Hiding or deleting it would weaken the evidence: the correct
repair is to authenticate the historical verifier and call its verification
API behind a new, strictly isolated v2 boundary.

This erratum changes no CSL, data, scientific hypothesis, expected chemistry,
runtime sequence, timing rule, retry policy, one-shot boundary, or execution
authority. The historical v1 file remains byte-for-byte immutable.

## Corrected isolation boundary

The v2 entrypoint must read the historical v1 verifier as a stable regular
non-symlink file and authenticate both its byte count and SHA-256 before
compiling the captured bytes. It must not import v1 by a search-path name, run
v1's CLI, patch v1 source, or substitute a reimplementation. It invokes only
the authenticated v1 `verify_archive` API and then type-checks the complete
canonical result.

The CLI accepts a visible `PYTHONPATH` only when all four immutable interpreter
flags are exactly one: `isolated`, `ignore_environment`, `no_user_site`, and
`dont_write_bytecode`. It rejects `PYTHONHOME`, `PYTHONSTARTUP`,
`PYTHONINSPECT`, and `PYTHONUSERBASE` when any is visible. Environment strings
such as `PYTHONDONTWRITEBYTECODE=1` cannot substitute for the immutable
`dont_write_bytecode` flag. The fresh `python -I -B` process imports its v2
standard-library dependencies before loading authenticated v1 bytes, so a
hostile module planted only on `PYTHONPATH` is neither searched nor executed.

All expected user-facing rejections must be a single
`VERIFICATION_ERROR: ...` line on stderr with exit status one and no traceback.
Successful output remains the exact historical run-001 result. A future Q4
qualifier may execute v2 exactly once; it must retain and authenticate v1 and
v2 independently.

## Attempt and custody consequence

Attempt-005 is consumed and cannot be resumed, cleaned, relabeled, retried, or
used as a qualification success. Its closure and verifier are new G8 inputs.
Any future qualification uses fresh attempt-006 ROOT, SCRATCH, EVIDENCE,
package, unbound-control, and output namespaces. Q4 v5 is prospective and may
be created only by a separately authorized successful fresh qualifier. Its
identity alone grants no run-002 authority.

<!-- CONTRACT:BEGIN -->
```json
{
  "schema": "waferqeq.m4-run002-run001-replay-isolation-semantics-erratum-v1",
  "version": 1,
  "status": "compiler-free-governance-repair-no-authority",
  "predecessor": {
    "g7_commit": "75a03b23d26fa5cbd401eac94be3d6c846bbe579",
    "g7_tree": "5ff3496a7e2c150d4914a22637298b6978a96cb3",
    "scientific_bytes_changed_by_erratum": false
  },
  "q4_attempt005": {
    "closure": {
      "path": "provenance/m4/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json",
      "bytes": 29339,
      "sha256": "e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a"
    },
    "failure_class": "container-python-environment-custody-mismatch",
    "failure_stage": "failure-replay",
    "successful_prefix": [
      "package-and-prelaunch-custody",
      "mount-probe-and-home-containment",
      "focused-tests-463-passed",
      "q4-attempt002-failure-replay",
      "q4-attempt003-failure-replay",
      "q4-attempt004-failure-replay"
    ],
    "host_only_oracle_executed": false,
    "inactive_gate_executed": false,
    "qualification_record_created": false,
    "run002_claim_created": false,
    "simulator_or_runtime_executed": false,
    "physical_wse3_executed": false
  },
  "corrected_run001_replay_contract": {
    "historical_v1": {
      "path": "tools/verify_m4_v2_run001_failure_closure.py",
      "bytes": 37580,
      "sha256": "974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2",
      "bytes_must_remain_unchanged": true,
      "cli_executed": false,
      "authenticated_verify_archive_api_executed": true
    },
    "corrected_v2": {
      "path": "tools/verify_m4_v2_run001_failure_closure_v2.py",
      "bytes": 7505,
      "sha256": "b2d675544294a602ebe46ceb8d9bdd54400b6ac7a0691945623be358da4a83e8",
      "prospective_q4_replay_executions_exactly": 1,
      "result_must_type_equal_v1_canonical_result": true
    },
    "required_immutable_sys_flags": {
      "isolated": 1,
      "ignore_environment": 1,
      "no_user_site": 1,
      "dont_write_bytecode": 1
    },
    "visible_pythonpath": {
      "permitted": true,
      "ignored_by_required_interpreter": true,
      "scrubbing_or_concealment_required": false
    },
    "other_visible_python_injection_variables_forbidden": [
      "PYTHONHOME",
      "PYTHONSTARTUP",
      "PYTHONINSPECT",
      "PYTHONUSERBASE"
    ],
    "hostile_pythonpath_import_must_not_execute": true,
    "mutable_environment_flag_spoof_must_not_satisfy_immutable_flags": true,
    "failure_surface": {
      "exit_status": 1,
      "stderr_lines": 1,
      "prefix": "VERIFICATION_ERROR: ",
      "traceback_allowed": false
    }
  },
  "prospective_q4_v5": {
    "path": "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v5.json",
    "schema": "waferqeq.m4-sparse-multicast-run002-preactivation-qualification",
    "version": 5,
    "required_status": "compiler-free-run002-preactivation-passed",
    "attempt005_failure_replay_required": true,
    "fresh_attempt006_namespaces_required": true,
    "authority_granted_by_identity": false,
    "bytes": null,
    "sha256": null
  },
  "scientific_contract_changed": false,
  "authority": {
    "compile_authorized": false,
    "materialization_authorized": false,
    "fabric_simulator_execution_authorized": false,
    "retained_timing_authorized": false,
    "outcome_access_authorized": false,
    "physical_wse3_execution_authorized": false,
    "automatic_retry_authorized": false,
    "scope_expansion_authorized": false
  },
  "claim_boundary": "Non-authorizing compiler-free governance repair only; attempt-005 is consumed; no retry, compilation, simulator/runtime, timing, wrapper execution, run-002 claim creation, outcome access, or physical WSE-3 authority is granted."
}
```
<!-- CONTRACT:END -->

## Non-authorization

This erratum records why attempt-005 stopped and defines the minimum sound
replay repair. It does not itself authorize a fresh qualifier, Q4 record
creation, wrapper execution, claim creation, compilation, runtime or simulator
execution, timing, outcome access, automatic retry, cleanup, or physical WSE-3.
