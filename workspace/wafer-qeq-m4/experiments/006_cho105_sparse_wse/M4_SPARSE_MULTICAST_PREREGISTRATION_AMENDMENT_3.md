# M4 sparse multicast preregistration amendment 3

**Status: prospective recovery document; grants no compile or execution authority**

**Document date:** 2026-08-17

## Purpose and observed predecessor

Amendment 2 authorized exactly one `m4-v2-run-001` attempt. That attempt is
consumed. Its only compiler invocation stopped at a lexical parse error in
`pe_m4_sparse_multicast_v2.csl`: the SDK 2.10 compiler rejected the standalone
identifier token `packed` at line 401, column 7. The retained failure closure
records that no compiled-tree audit, materialization, Fabric Simulator run,
timer-free device qualification, retained timing, chemistry result,
performance result, or physical WSE-3 execution followed the failure.

The run-001 claim and partial compiler tree are historical evidence. They must
not be deleted, renamed, reused, copied into a later campaign, or promoted.
Run-001 is not retryable under Amendment 2.

## Minimal source repair

The repair commit changes the V2 PE program only by renaming twelve executable
identifier tokens from `packed` to `packed_index` in `pack_vertical` and
`unpack_vertical`. Replacing those twelve `packed_index` tokens with `packed`
reconstructs the exact 30,728-byte run-001 PE source with SHA-256
`5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012`.
The repaired source is 30,800 bytes with SHA-256
`c1b3459769d9c957c50512870174596e82235eb233b93c0bc5c4468d4541a2b2`.
This is a lexical repair, not a change to the communication schedule,
arithmetic, ABI, task/color/DSR assignment, arm definition, or endpoint.

Compiler acceptance of the repaired source has not yet been observed. Static
normalization closes the known failure mechanism but is not represented as a
general CSL parser or as evidence that another compile will succeed.

## Scientific inheritance

The scientific contract is unchanged. P is packed-exact and S is
graph-selective packed-sparse in one common compiled image; the same-image P
arm is the causal denominator. Fresh retained processes remain ordered
`P,S,S,P`. Correctness remains mandatory before timing is eligible. The paired
difference remains `D_r = C_S,r - C_P,r`, the primary statistic remains the
median of the paired differences, directional support still requires every
retained difference and their median to be negative, and the preregistered
strong-effect threshold remains a reduction of at least 5%.

## Prospective run-002 boundary

If, and only if, a compiler-free qualification is committed and the owner
subsequently activates a separate Amendment 3 receipt, a fresh campaign may
use ID `m4-v2-run-002`, claim
`/home/ubuntu/.waferqeq-m4-v2-run-002.claim`, and repository-relative result
root `results/m4-v2-run-002`. The prospective sequence is one fresh WSE-3
compile, one independent compiled-tree audit, two fresh timer-free
qualification arms in P,S order plus one aggregate and one verification
process, followed only conditionally by four fresh retained arms in P,S,S,P
order plus one aggregate and one verification process.

This document is not that activation. It authorizes no compiler, runtime,
Fabric Simulator, timing, outcome access, automatic retry, overwrite, scope
expansion, or physical WSE-3 execution. Future gate, wrapper, qualification,
and test hashes are intentionally deferred until those bytes exist and are
qualified; the document does not create circular or speculative byte
bindings.

<!-- CONTRACT:BEGIN -->
```json
{
  "schema": "waferqeq-m4-preregistration-amendment-3-document-v1",
  "version": 1,
  "document_date_utc": "2026-08-17",
  "document_authority": {
    "compile_authorized": false,
    "execution_authorized": false,
    "observations_recorded_for_run002": false,
    "current_authority_source": "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json"
  },
  "predecessor": {
    "run001_activation_commit": "478a8079a58af174afd9df70656c5badb7a4f3de",
    "failure_closure_commit": "c24ec9955f330a81c912a9005d00d938fe83898a",
    "source_repair_commit": "aac03152703fc91c3d9af7e5cb2ff291289f10a6",
    "amendment_2_receipt": {
      "path": "provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json",
      "sha256": "93e579793a39d7fb49d89ade73caf9b6029db49c75c2e48273d25c0116d2be5b"
    },
    "run001_failure_closure": {
      "path": "provenance/m4/m4_v2_run001_failure_closure_v1.json",
      "bytes": 11482,
      "sha256": "881587d63b9992c04e4d7f8c51e12d78a595c1cb110cd56462556fc5eddc60c2"
    },
    "run001_archive_manifest": {
      "path": "provenance/m4/run001-evidence/m4_v2_run001_failure_archive_manifest_v1.json",
      "bytes": 9179,
      "sha256": "fc18d9ac472bd15c23d020f5780aa1e3c91e793dd912627dc93e56e511930c9f"
    },
    "external_archive": {
      "name": "wafer-qeq-m4-run-001-compile-failure-478a8079.tar",
      "bytes": 133120,
      "sha256": "e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3",
      "retained_outside_repository": true
    }
  },
  "run001_terminal_observation": {
    "campaign_id": "m4-v2-run-001",
    "status": "consumed-terminal-compile-syntax-failure",
    "compiler_executed": true,
    "compiled_tree_audit_executed": false,
    "materialization_executed": false,
    "fabric_simulator_executed": false,
    "timer_free_qualification_executed": false,
    "retained_timing_executed": false,
    "chemistry_outcome_observed": false,
    "performance_outcome_observed": false,
    "physical_wse3_executed": false
  },
  "lexical_repair": {
    "path": "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl",
    "before": {
      "bytes": 30728,
      "sha256": "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012",
      "identifier": "packed"
    },
    "after": {
      "bytes": 30800,
      "sha256": "c1b3459769d9c957c50512870174596e82235eb233b93c0bc5c4468d4541a2b2",
      "identifier": "packed_index"
    },
    "executable_identifier_token_replacements_exactly": 12,
    "reverse_normalization_reconstructs_before_bytes": true,
    "scientific_logic_changed": false,
    "compiler_acceptance_observed": false
  },
  "scientific_contract": {
    "arms": {
      "P": "packed_exact",
      "S": "packed_sparse"
    },
    "control_denominator": "same-image-P",
    "fixed_process_order": ["P", "S", "S", "P"],
    "primary_difference": "D_r = C_S,r - C_P,r",
    "primary_statistic": "median_r(D_r)",
    "directional_support": "median_r(D_r) < 0 and every retained D_r < 0",
    "correctness_mandatory": true,
    "strong_effect_threshold_percent": 5
  },
  "proposed_run002": {
    "campaign_id": "m4-v2-run-002",
    "machine_global_claim": "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
    "results_root": "results/m4-v2-run-002",
    "campaigns_maximum": 1,
    "fresh_campaign_root_required": true,
    "overwrite_allowed": false,
    "automatic_retry_authorized": false,
    "compile": {
      "cslc_invocations_exactly": 1,
      "compiled_tree_audit_invocations_exactly": 1,
      "calibration_compile_authorized": false,
      "arch": "wse3"
    },
    "qualification": {
      "fresh_arm_processes_exactly": 2,
      "aggregate_processes_exactly": 1,
      "verification_processes_exactly": 1,
      "total_processes_exactly": 4,
      "arm_order": ["P", "S"],
      "timer_entrypoints_allowed": false
    },
    "retained": {
      "conditionally_authorized": false,
      "fresh_arm_processes_exactly": 4,
      "aggregate_processes_exactly": 1,
      "verification_processes_exactly": 1,
      "total_processes_exactly": 6,
      "arm_order": ["P", "S", "S", "P"]
    },
    "physical_wse3_execution_authorized": false
  },
  "future_artifacts": {
    "activation_gate_path": "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
    "wrapper_path": "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
    "preactivation_qualification_path": "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v1.json",
    "activation_receipt_path": "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json",
    "hashes_deferred_to_preactivation_and_active_receipt": true
  },
  "nonclaims": {
    "repaired_source_compiles": false,
    "run002_campaign_ready": false,
    "run002_compiler_executed": false,
    "run002_simulator_executed": false,
    "run002_timing_observed": false,
    "run002_scientific_outcome_observed": false,
    "physical_wse3_executed": false
  }
}
```
<!-- CONTRACT:END -->
