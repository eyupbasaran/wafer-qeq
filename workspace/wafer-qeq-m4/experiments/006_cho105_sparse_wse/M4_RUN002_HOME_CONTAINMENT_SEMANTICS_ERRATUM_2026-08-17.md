# M4 run-002 home-containment semantics erratum

**Status: compiler-free governance repair record; grants no execution authority**

**Document date:** 2026-08-17

## Scope

This erratum records why the single Q4 attempt-004 mount probe stopped before
persisting a mount record or running focused tests. It corrects the evidence
semantics for a future qualification in fresh attempt-005 namespaces. It does
not activate Amendment 3, authorize a qualifier or wrapper invocation, create
a run-002 claim, or authorize compilation, materialization, Cerebras runtime
or Fabric Simulator execution, timing, outcome access, or physical WSE-3
execution. Attempt-004 remains consumed, terminal, and preserved.

The repair changes no CSL, scientific arm, P/S order, endpoint, statistic,
correctness rule, or strong-effect threshold.

## Attempt-004 diagnosis

Both corrected historical failure-closure replays passed. The next stage, the
mount probe, emitted exactly `ERROR: broad /home/ubuntu mount is present` and
exited 1. It stopped before its first persistence write. No mount record,
focused-test result, host-only oracle, inactive-gate result, Q4 qualification,
run-002 result, or run-002 claim was created.

The probe classified every exact `/home/ubuntu` mount target as a broad host
home bind. That predicate is invalid for the frozen launcher. The launcher
uses SingularityCE `-C` / `--containall`. The SingularityCE 4.1 user guide
states that `--containall` does not mount host `$HOME`; it creates an in-memory
temporary directory at the container `$HOME` point instead:

<https://docs.sylabs.io/guides/4.1/user-guide/bind_paths_and_mounts.html#contain-containall>

Therefore, mount presence at the home target is not by itself evidence that
host-home contents are exposed.

## Corrected home-containment evidence

A future mount-evidence v3 record must preserve the one exact raw
`/proc/self/mountinfo` line whose decoded target is `/home/ubuntu`. It must
record and internally authenticate the raw line, numeric mount identifiers,
major/minor device, decoded root and mount point, complete ordered unique
mount-option list, optional fields, filesystem type, decoded source, and
complete ordered unique super-option list. The gate validates those fields
against a fresh parse of the retained raw line and requires exactly one of
`ro` or `rw` in the mount-option list. Source and filesystem values are not
prejudged here because attempt-004 stopped before retaining that evidence.

The exact user-bind allowlist remains limited to the sealed external run-001
archive, consumed run-001 claim, and frozen SDK directory, all read-only. A
whole-home user bind remains forbidden. The repository-root working-directory
bind remains the separately qualified read-write mount.

Host-home non-exposure requires a fresh 37-byte regular mode-`0400` sentinel
under host `/home/ubuntu` outside every requested bind. The qualification
record must bind its path, bytes, SHA-256, type, symlink state, and mode before
the container probe; record that it is invisible inside the container; bind
the same host facts after the probe; and require exact before/after equality.
The ledger must separately record both `host_home_exposed:false` and
`unbound_home_control_visible:false`. Neither a containment classification nor
mountinfo metadata can substitute for the sentinel observation.

A dedicated `home-containment-host.json` v1 record must bind the exact
APPTAINER bindpath and both host sentinel snapshots to the successful
`mount-probe.json`. Its `mount_record` object has exact `path`, `bytes`,
`sha256`, and `host_rehashed:true` fields. The builder must require that
binding to equal the independently host-rehashed successful probe record; it
must reject a host record and mount record assembled from different probes.

The top-level qualification advances to preactivation version 4. Its embedded
mount evidence and container-bind ledger advance to version 3. Legacy
`broad_home_bind_present` is rejected because it conflates mount-target
presence with host-content exposure.

## Recovery boundary

The G7 changes are a local, uncommitted governance candidate until reviewed
and frozen. A future qualification must use fresh attempt-005 namespaces and
a separately controlled single invocation. A successful compiler-free
qualification would still grant no campaign activation. Compilation or any
simulator/runtime execution requires a separate active owner receipt.

<!-- CONTRACT:BEGIN -->
```json
{
  "schema": "waferqeq.m4-run002-home-containment-semantics-erratum-v1",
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
    "g6_commit": "72a56bd5a3769204818ae01c756d0da516e59c04",
    "g6_tree": "e7ac3eb1d16a63fbc6500f384fa2e69435459da1",
    "scientific_bytes_changed_by_erratum": false
  },
  "q4_attempt004": {
    "closure": {
      "bytes": 18933,
      "path": "provenance/m4/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json",
      "sha256": "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b"
    },
    "failure_class": "container-home-containment-semantics-mismatch",
    "failure_stage": "mount-probe",
    "focused_tests_executed": false,
    "mount_record_created": false,
    "program_stderr": {
      "bytes": 43,
      "sha256": "9f839209ccfdd47cb52e94240e897dc0b65d84a52750b1292199dcbe34716ffe"
    },
    "qualification_record_created": false,
    "run002_claim_created": false,
    "status": "consumed-terminal-compiler-free-contained-home-mount-misclassification"
  },
  "corrected_home_containment_contract": {
    "container_bind_schema": "waferqeq.m4-run002-container-bind-qualification-v3",
    "mount_evidence_schema": "waferqeq.m4-run002-q4-mount-evidence-v3",
    "contained_home_mount": {
      "classification": "containall-private-home",
      "decoded_exact_target": "/home/ubuntu",
      "mountinfo_fields_retained_exactly": [
        "mount_id",
        "parent_id",
        "major_minor",
        "root",
        "mount_point",
        "mount_options",
        "optional_fields",
        "filesystem_type",
        "mount_source",
        "super_options"
      ],
      "raw_mountinfo_line_authenticated": true,
      "source_or_filesystem_allowlist_frozen_before_observation": false
    },
    "explicit_apptainer_bindpath": {
      "exact_allowlist_required": true,
      "host_home_root_entry_present": false,
      "roles": [
        "external-run001-archive",
        "run001-claim",
        "frozen-sdk-directory"
      ],
      "value_and_sha256_required": true
    },
    "host_home_control": {
      "bytes": 37,
      "host_before_and_after_identity_required": true,
      "host_mode": "0400",
      "inside_visible": false,
      "regular_non_symlink_required": true
    },
    "host_evidence_record": {
      "filename": "home-containment-host.json",
      "mount_record_binding_fields": [
        "path",
        "bytes",
        "sha256",
        "host_rehashed"
      ],
      "mount_record_binding_must_equal_successful_probe": true,
      "mount_record_host_rehashed": true,
      "schema": "waferqeq.m4-run002-q4-home-containment-host-evidence-v1",
      "splice_between_probe_records_allowed": false
    },
    "host_home_exposed": false,
    "host_home_user_bind_requested": false,
    "legacy_broad_home_bind_present_key_allowed": false,
    "unbound_home_control_visible": false
  },
  "prospective_q4_v4": {
    "attempt004_failure_replay_required": true,
    "authority_granted_by_identity": false,
    "bytes": null,
    "fresh_attempt005_namespaces_required": true,
    "path": "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v4.json",
    "required_status": "compiler-free-run002-preactivation-passed",
    "schema": "waferqeq.m4-sparse-multicast-run002-preactivation-qualification",
    "sha256": null,
    "version": 4
  },
  "required_sequence": {
    "attempt004_state_preserved": true,
    "fresh_attempt005_namespaces_required": true,
    "g7_candidate_grants_qualification_authority": false,
    "qualification_grants_campaign_activation": false,
    "separate_active_owner_receipt_required_before_campaign_execution": true
  },
  "scientific_contract_changed": false,
  "claim_boundary": "Compiler-free correction of contained-home evidence semantics only; no retry, qualifier invocation, compilation, simulator/runtime execution, timing, outcome access, run-002 claim, wrapper execution, overwrite, scope expansion, or physical WSE-3 authority."
}
```
<!-- CONTRACT:END -->
