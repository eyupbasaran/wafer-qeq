# M4 run-002 container-bind procedural repair addendum

**Status: compiler-free recovery record; grants no compile or execution authority**

**Document date:** 2026-08-17

## Scope

This addendum records a procedural failure discovered while attempting the
compiler-free Q3 preactivation qualification at G3 commit
`33deff448d313e99e7e443aa8ea8cdb60d823c2a`, and the result of a separately
authorized, narrowly scoped container-mount capability probe. It does not
amend the M4 scientific comparison, activate Amendment 3, or authorize a
run-002 claim, compiler invocation, materialization, Fabric Simulator or
runtime process, timing access, chemistry or performance outcome access, or
physical WSE-3 execution.

The bytes of Amendment 3 and its inactive receipt remain unchanged. This
addendum is a later procedural record. It must not be read as an activation
receipt or as retroactive authority for Q3.

## Consumed Q3 attempt

Q3 attempt 001 is terminal and retained. Its focused test stage collected 256
tests: 229 passed and 27 failed. Every failure was caused by the authenticated
sibling run-001 archive being invisible inside the frozen `cs_python`
container. No CSL compiler, compiled-tree audit, materialization, Fabric
Simulator, Cerebras runtime, timing, chemistry observation, performance
observation, physical WSE-3 execution, run-002 claim, or run-002 results root
followed. The byte-exact closure is stored at
`provenance/m4/m4_run002_q3_attempt001_failure_closure_v1.json`.

The failure is procedural rather than a result about the kernel. The frozen
launcher bound only its host current working directory and temporary
directory. The unchanged run-002 wrapper had the same class of visibility risk
for external authenticated inputs and retained host evidence. Retrying only
the qualifier would therefore have left the campaign path unsound.

## Compiler-free capability observation

After explicit authorization, exactly one v5/v4 probe ran in the fresh remote
namespace `/home/ubuntu/wafer-qeq-m4-cs-python-bind-probe-v5`. It exercised
only one read-only file bind, one read-only directory bind, one read-write
directory bind, and one unbound control. The probe exited zero and reported
that both read-only inputs were visible and rejected writes with `EROFS`, the
read-write marker was created, all three mount contracts appeared in
`/proc/self/mountinfo`, and the unbound control remained invisible.

The remote probe namespace is retained outside Git. This document binds the
frozen probe programs, exact result, and audited custody facts as an external
observation; it does not claim that the retained evidence files are repository
artifacts. The observation establishes only that the specific
`APPTAINER_BINDPATH` contract worked with the identified launcher and SDK
image on the identified host. It does not establish that any current or future
M4 wrapper implements that contract correctly.

## Required G4 and Q4 boundary

A tracked G4 procedural repair may centralize every `cs_python` launch behind
one fail-closed helper and supply only the exact path capabilities required by
each stage. At minimum, authenticated external inputs and claim/evidence
directories must be given explicit read-only or read-write treatment according
to their role; inherited Apptainer, Singularity, Python, pytest, Git, dynamic
loader, and shell-injection controls must be rejected or replaced by the
frozen clean-environment contract. The repair must not change the CSL kernel,
scientific arms, P/S process order, endpoint, statistic, correctness rule, or
strong-effect threshold.

G4 is not qualified merely by being committed. A fresh compiler-free Q4 must
bind the exact G4 commit and independently verify the repair, full relevant
test suite, gate and wrapper contracts, authenticated external archive
visibility, evidence retention, and absence of a run-002 claim. Q4 must use
fresh namespaces and must not overwrite, delete, reuse, or rename the terminal
Q3 attempt or its evidence.

Only after G4 and Q4 pass may the owner consider a separate active Amendment 3
receipt that binds the exact G4 and Q4 bytes. This addendum, G4, and Q4
themselves confer no authority to compile or execute the campaign. A failed Q4
must stop and be closed without automatic retry or scope expansion.

<!-- CONTRACT:BEGIN -->
```json
{
  "schema": "waferqeq.m4-run002-container-bind-repair-addendum-v1",
  "version": 1,
  "document_date_utc": "2026-08-17",
  "status": "compiler-free-procedural-recovery-no-authority",
  "authority": {
    "amendment_3_activated": false,
    "run002_claim_authorized": false,
    "compiler_authorized": false,
    "materialization_authorized": false,
    "fabric_simulator_or_runtime_authorized": false,
    "timing_or_outcome_access_authorized": false,
    "physical_wse3_authorized": false,
    "automatic_retry_authorized": false,
    "overwrite_delete_or_reuse_authorized": false
  },
  "preserved_predecessors": {
    "g3_commit": "33deff448d313e99e7e443aa8ea8cdb60d823c2a",
    "amendment_3": {
      "path": "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md",
      "bytes": 8468,
      "sha256": "29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327"
    },
    "amendment_3_inactive_receipt_path": "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json",
    "amendment_3_and_receipt_modified_by_addendum": false
  },
  "q3_attempt001": {
    "id": "m4-run002-q3-qualification-attempt-001",
    "status": "consumed-terminal-compiler-free-qualification-failure",
    "closure": {
      "path": "provenance/m4/m4_run002_q3_attempt001_failure_closure_v1.json",
      "bytes": 9609,
      "sha256": "a23a399a7a5a57428455c0ea466e6d4c0e5a023cd010d0a057c797a44837d247"
    },
    "failure_class": "container-path-visibility",
    "tests_collected": 256,
    "tests_passed": 229,
    "tests_failed": 27,
    "compiler_executed": false,
    "simulator_or_runtime_executed": false,
    "timing_or_outcomes_observed": false,
    "run002_claim_created": false,
    "run002_results_created": false
  },
  "capability_probe": {
    "authorization_scope": "exactly-one-compiler-free-v5-v4-bind-capability-probe",
    "remote_namespace": "/home/ubuntu/wafer-qeq-m4-cs-python-bind-probe-v5",
    "retained_outside_git": true,
    "host": {
      "ssh_target": "ubuntu@16.171.34.189",
      "hostname": "ip-172-31-47-234",
      "machine_id_sha256": "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"
    },
    "frozen_programs": {
      "shell_v5": {
        "bytes": 10495,
        "mode": "0400",
        "sha256": "5b5787d3fb61d734060bfa8e7f8333016d93f96ae3209970ed2ba0beb71fbbe7"
      },
      "python_v4": {
        "bytes": 3382,
        "mode": "0400",
        "sha256": "bd036baaab74c16124b92858769c97cc946c68fd70cda8455b9286872d77fa00"
      }
    },
    "result": {
      "status": "mount-contract-passed",
      "mountinfo_read_only_directory": true,
      "mountinfo_read_only_file": true,
      "mountinfo_read_write_directory": true,
      "read_only_directory_write_rejected_with_erofs": true,
      "read_only_file_write_rejected_with_erofs": true,
      "read_only_inputs_visible": true,
      "read_write_marker_created": true,
      "unbound_control_visible": false
    },
    "result_stdout": {
      "bytes": 352,
      "sha256": "208d0314c0c4158c185329ade853b66637a4e146fb6b0e4877706e51738d0b41"
    },
    "exit_status": {
      "bytes": 2,
      "sha256": "9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa",
      "value": 0
    },
    "launcher_stderr": {
      "bytes": 175,
      "sha256": "e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e"
    },
    "read_write_marker": {
      "bytes": 33,
      "mode": "0600",
      "sha256": "84d5e584d0a3038949bd4ef45407794187ff2385c3fca14956d31842d04aad9d"
    },
    "bind_ledger_sha256": "465d9135265fbe73e764c1b24f167f32d23c3f6a37d40fc4c49ea96c3deb78bf",
    "pre_process_census": {
      "bytes": 7092,
      "sha256": "38272423936e02f9a1c6372c24c0251ad457b49bcea3e7d6da3902f537722c89",
      "relevant_processes": []
    },
    "post_process_census": {
      "bytes": 7109,
      "sha256": "61938e105f298a14ebcb9fd5e28fca1a6e2ece4ada5ef8b907e0be6ab45091af",
      "relevant_processes": []
    },
    "namespace_inventory": {
      "directories": 8,
      "directory_mode": "0700",
      "regular_files": 13,
      "symlinks": 0,
      "special_files": 0,
      "tmp_empty": true
    },
    "run002_claim_absent": true,
    "compiler_simulator_runtime_timing_or_wse_executed": false,
    "run002_wrapper_executed": false,
    "claim_boundary": "Scoped host/container mount-capability observation only; does not qualify or authorize an M4 campaign wrapper."
  },
  "required_sequence": {
    "g4": "tracked procedural wrapper, gate, test, closure, and addendum repair commit",
    "q4": "fresh compiler-free qualification bound to the exact G4 commit",
    "activation": "separate owner-approved active Amendment 3 receipt bound to exact G4 and Q4 bytes",
    "order": ["G4", "Q4", "separate-owner-activation"],
    "q4_must_pass_before_activation": true,
    "fresh_q4_namespaces_required": true,
    "q3_attempt001_reuse_authorized": false
  },
  "prospective_q4_identity": {
    "path": "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json",
    "schema": "waferqeq.m4-sparse-multicast-run002-preactivation-qualification",
    "version": 2,
    "required_status": "compiler-free-run002-preactivation-passed",
    "sha256": null,
    "bytes": null,
    "authority_granted_by_identity": false
  },
  "scientific_contract_changed": false,
  "claim_boundary": "Procedural recovery and external probe observation only; no compiler, simulator/runtime, timing, outcome, run-002 claim, retry, overwrite, scope-expansion, or physical WSE-3 authority."
}
```
<!-- CONTRACT:END -->
