# M4 run-002 mount-denial semantics erratum

**Status: compiler-free governance repair record; grants no execution authority**

**Document date:** 2026-08-17

## Scope

This erratum records why the single authorized Q4 attempt-002 mount probe
stopped after its exact mount checks and before focused tests. It corrects the
procedural evidence schema for a future, separately authorized qualification.
It does not activate Amendment 3, authorize another qualifier invocation,
create a run-002 claim, or authorize compilation, materialization, Fabric
Simulator or Cerebras runtime execution, timing, outcome access, or physical
WSE-3 execution.

The repair changes no CSL, scientific arm, P/S order, endpoint, statistic,
correctness rule, or strong-effect threshold. The terminal attempt-002 state
must remain preserved.

## What attempt-002 established

The frozen probe checked exact entries in `/proc/self/mountinfo` before its
first write-open. Its retained control-flow diagnostic therefore establishes,
by inference from the frozen program rather than from a separately retained
raw mountinfo file, that the external run-001 archive, run-001 claim, and SDK
directory passed exact-target `ro` checks and the repository root passed its
exact-target `rw` check.

The next operation attempted to open the authenticated external archive with
`O_WRONLY`. The archive was a mode-`0400` regular file. Linux discretionary
access control rejected the open with `EACCES` (13) before the read-only
filesystem path could report `EROFS` (30). No writable descriptor was
returned and no write occurred. The frozen probe admitted only `EROFS`, so it
failed closed even though its primary mount contract was satisfied.

Attempt-002 is consumed and terminal. Its canonical closure is
`provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json`,
26,816 bytes, SHA-256
`133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48`.

## Corrected evidence semantics

For every read-only input, a future ledger must still record an exact
mountinfo target and the exact option object `{"ro":true,"rw":false}`. The
repository-root bind must record an exact target and
`{"ro":false,"rw":true}`. These mountinfo facts are primary and mandatory.

Write-open denial is a separate defense-in-depth observation. It must record
`write_open_rejected:true` and the actual, matching errno pair. The only
admissible pairs are `{"name":"EACCES","number":13}` and
`{"name":"EROFS","number":30}`. Names and numbers may not be mixed. Integers
must be actual JSON integers, not booleans, and every ledger object has exact
keys with no extensions. An `EACCES` denial without the mandatory exact
read-only mountinfo evidence is not proof of a read-only bind.

## Earlier fixture probe remains valid

The separately authorized v5 shell/v4 Python capability probe remains a valid
observation of its disclosed fixture inputs. Its read-only file and directory
write attempts returned `EROFS`, its exact read-only and read-write
mountinfo checks passed, and its unbound control remained invisible. This
erratum does not rewrite that observation as `EACCES` or invalidate it.
Different DAC permissions can change which legitimate denial is observed
first while the mount remains read-only.

## Recovery boundary

The G5 changes are an uncommitted governance candidate until separately
reviewed and frozen. Any future compiler-free qualification requires fresh
explicit authorization, fresh namespaces, exact custody bindings, and a
single invocation limit. A later successful qualification would still grant
no campaign activation. Compilation or simulator/runtime execution requires a
separate owner-approved activation record.

<!-- CONTRACT:BEGIN -->
```json
{
  "schema": "waferqeq.m4-run002-mount-denial-semantics-erratum-v1",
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
    "run002_claim_authorized": false,
    "run002_wrapper_execution_authorized": false,
    "timing_or_outcome_access_authorized": false
  },
  "predecessor": {
    "g4r_commit": "3d3a78f4c6442e4e9c3479360d0d942b81941041",
    "g4r_tree": "f8d8171bd20cd5cce02a3b2f0a5220d91a86a4bf",
    "scientific_bytes_changed_by_erratum": false
  },
  "q4_attempt002": {
    "closure": {
      "bytes": 26816,
      "path": "provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
      "sha256": "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48"
    },
    "failure_class": "controlled-errno-contract-mismatch",
    "frozen_expected_errno": {
      "name": "EROFS",
      "number": 30
    },
    "mountinfo_checks_passed_before_write_open_by_frozen_control_flow": true,
    "observed_errno": {
      "name": "EACCES",
      "number": 13
    },
    "qualification_record_created": false,
    "run002_claim_created": false,
    "status": "consumed-terminal-compiler-free-mount-probe-failure",
    "write_open_succeeded": false,
    "write_performed": false
  },
  "corrected_container_bind_contract": {
    "schema": "waferqeq.m4-run002-container-bind-qualification-v2",
    "mountinfo": {
      "exact_target_required": true,
      "read_only_roles": [
        "external_run001_archive",
        "run001_claim",
        "sdk_directory"
      ],
      "read_only_options": {
        "ro": true,
        "rw": false
      },
      "repository_root_options": {
        "ro": false,
        "rw": true
      },
      "repository_root_role": "repository_root_pwd_bind"
    },
    "write_open_denial": {
      "actual_errno_required": true,
      "allowed_errno_pairs": [
        {
          "name": "EACCES",
          "number": 13
        },
        {
          "name": "EROFS",
          "number": 30
        }
      ],
      "errno_name_number_pair_must_match": true,
      "mountinfo_remains_primary": true,
      "write_open_rejected_must_be_true": true
    },
    "typing": {
      "boolean_is_not_integer": true,
      "exact_keys_required": true,
      "unknown_keys_rejected": true
    }
  },
  "preserved_v5_fixture_probe": {
    "observation_remains_valid": true,
    "python_v4": {
      "bytes": 3382,
      "sha256": "bd036baaab74c16124b92858769c97cc946c68fd70cda8455b9286872d77fa00"
    },
    "read_only_directory_write_open_errno": {
      "name": "EROFS",
      "number": 30
    },
    "read_only_file_write_open_errno": {
      "name": "EROFS",
      "number": 30
    },
    "shell_v5": {
      "bytes": 10495,
      "sha256": "5b5787d3fb61d734060bfa8e7f8333016d93f96ae3209970ed2ba0beb71fbbe7"
    },
    "unbound_control_visible": false
  },
  "required_sequence": {
    "fresh_namespaces_required": true,
    "g5_candidate_grants_qualification_authority": false,
    "next_qualification_requires_fresh_owner_authorization": true,
    "qualification_grants_campaign_activation": false,
    "separate_owner_activation_required_before_campaign_execution": true
  },
  "scientific_contract_changed": false,
  "claim_boundary": "Compiler-free correction of mount-denial evidence semantics only; no retry, qualifier invocation, compilation, simulator/runtime execution, timing, outcome access, run-002 claim, wrapper execution, overwrite, scope expansion, or physical WSE-3 authority."
}
```
<!-- CONTRACT:END -->
