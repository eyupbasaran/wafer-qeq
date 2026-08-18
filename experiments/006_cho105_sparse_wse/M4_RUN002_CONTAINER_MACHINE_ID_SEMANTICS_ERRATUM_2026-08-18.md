# M4 run-002 container machine-ID semantics erratum

Date: 2026-08-18  
Status: compiler-free governance repair; non-authorizing  
Scope: consumed Q4 attempt-006 and a prospective fresh Q4 attempt-007

## Purpose

Q4 attempt-006 was a useful, terminal, compiler-free qualification attempt.
Its package and prelaunch custody, the four prior Q4 failure-closure replays,
mount and home-containment probe, 516 focused tests and JUnit verification,
corrected run-001 failure replay, host-only oracle, and inactive activation-gate
check completed. The attempt then stopped at the Q4 record builder. It did not
create Q4 v5, invoke the run-002 wrapper, create the run-002 claim or results
root, compile CSL, construct a Cerebras runtime, run the Fabric Simulator,
observe timing or scientific output, or execute physical WSE-3 hardware.

The terminal result exposed an identity-observation boundary mismatch. The
authorized host's `/etc/machine-id` was authenticated as a 33-byte regular
non-symlink file with SHA-256
`b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968`.
The frozen builder, running through `cs_python`, independently opened the same
pathname and observed a stable regular non-symlink file whose read returned
zero bytes. The builder therefore stopped with the exact line
`ERROR: input must not be empty: /etc/machine-id`. A matching pathname inside
the SDK container is not evidence that the object or bytes are identical to
the host object.

This erratum changes no CSL, data, scientific hypothesis, expected chemistry,
runtime sequence, timing rule, retry policy, one-shot boundary, or execution
authority. It does not infer whether the empty contained view came from the
SDK image, runtime synthesis, or a bind policy; that cause was not observed.

## Corrected machine-identity boundary

A future compiler-free qualifier must authenticate `/etc/machine-id` on the
host before entering `cs_python`. It must write one canonical, no-clobber host
machine-identity evidence record, reauthenticate that record immediately
before the Q4 builder, and pass the record to the builder as an explicit input.
The record must say that host-to-container pathname equivalence is not assumed.

The Q4 builder must authenticate the evidence record as a stable regular
non-symlink input and validate its complete typed schema. It must not read
`/etc/machine-id` from inside `cs_python`, infer host identity from a contained
pathname, replace missing evidence with an environment variable, or accept a
record that claims container-path equivalence. Q4 v6 must embed the canonical
record plus its exact byte count, SHA-256, derived attempt-007 evidence path,
and a true post-write host rehash assertion.

Any missing, empty, malformed, noncanonical, symlinked, changed, wrong-path,
wrong-governance, wrong-host-digest, or container-equivalence-claiming record
is terminal. No fallback read, retry, rewrite, overwrite, or path substitution
is permitted.

## Attempt and custody consequence

Attempt-006 is consumed and cannot be resumed, cleaned, relabeled, retried, or
used as a qualification success. Its canonical closure and verifier are new G9
inputs. A future qualification must replay that closure exactly once after the
attempt-005 replay and must use fresh attempt-007 ROOT, SCRATCH, EVIDENCE,
package, unbound-control, and Q4 output namespaces. Q4 v5 remains absent and
cannot be reconstructed or relabeled. Only prospective Q4 v6 may be created by
a separately authorized, successful fresh qualifier.

<!-- CONTRACT:BEGIN -->
```json
{
  "schema": "waferqeq.m4-run002-container-machine-id-semantics-erratum-v1",
  "version": 1,
  "status": "compiler-free-governance-repair-no-authority",
  "predecessor": {
    "g8_commit": "77131ff68d2aa59c7b2532a6c7e20fc645f5867e",
    "g8_tree": "903743767c5c89b113dac04d3abdcad411bacbc3",
    "scientific_bytes_changed_by_erratum": false
  },
  "q4_attempt006": {
    "closure": {
      "path": "provenance/m4/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json",
      "bytes": 14582,
      "sha256": "38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8"
    },
    "failure_class": "contained-machine-id-empty-input",
    "failure_stage": "q4-builder",
    "successful_prefix": [
      "package-and-prelaunch-custody",
      "q4-attempt002-failure-replay",
      "q4-attempt003-failure-replay",
      "q4-attempt004-failure-replay",
      "q4-attempt005-failure-replay",
      "bash-syntax",
      "mount-probe-and-home-containment",
      "focused-tests-516-passed-and-junit-verified",
      "corrected-run001-failure-replay",
      "host-only-oracle",
      "inactive-activation-gate"
    ],
    "q4_builder": {
      "exit_status": 1,
      "stdout": {
        "bytes": 0,
        "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
      },
      "stderr": {
        "bytes": 48,
        "sha256": "e8c26346426e584db3aed10097d35530835aa9361b092cc398acaea8d454d437",
        "exact_utf8": "ERROR: input must not be empty: /etc/machine-id\n"
      }
    },
    "qualification_record_created": false,
    "run002_claim_created": false,
    "simulator_or_runtime_executed": false,
    "physical_wse3_executed": false
  },
  "machine_identity_observations": {
    "host": {
      "path": "/etc/machine-id",
      "bytes": 33,
      "sha256": "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968",
      "regular_non_symlink": true,
      "symlink": false
    },
    "contained_builder_view": {
      "path": "/etc/machine-id",
      "bytes": 0,
      "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "regular_non_symlink": true,
      "symlink": false
    },
    "container_path_equivalence_assumed": false,
    "cause_of_empty_contained_view_observed": false
  },
  "corrected_host_machine_identity_contract": {
    "schema": "waferqeq.m4-run002-q4-host-machine-identity-evidence-v1",
    "version": 1,
    "required_status": "host-machine-identity-authenticated",
    "host_path": "/etc/machine-id",
    "host_bytes": 33,
    "host_sha256": "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968",
    "host_regular_non_symlink": true,
    "container_path_equivalence_assumed": false,
    "canonical_record_required": true,
    "no_clobber_creation_required": true,
    "host_rehash_before_builder_required": true,
    "builder_contained_machine_id_read_allowed": false,
    "fallback_identity_source_allowed": false
  },
  "prospective_q4_v6": {
    "path": "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json",
    "schema": "waferqeq.m4-sparse-multicast-run002-preactivation-qualification",
    "version": 6,
    "required_status": "compiler-free-run002-preactivation-passed",
    "attempt006_failure_replay_required": true,
    "host_machine_identity_evidence_required": true,
    "fresh_attempt007_namespaces_required": true,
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
  "claim_boundary": "Non-authorizing compiler-free governance repair only; attempt-006 is consumed; no retry, compilation, simulator/runtime, timing, wrapper execution, run-002 claim creation, outcome access, or physical WSE-3 authority is granted."
}
```
<!-- CONTRACT:END -->

## Non-authorization

This erratum records the observed host/contained identity boundary and the
minimum sound evidence handoff. It does not authorize a fresh qualifier, Q4
record creation, wrapper execution, claim creation, compilation, runtime or
simulator execution, timing, outcome access, automatic retry, cleanup, or
physical WSE-3 execution.
