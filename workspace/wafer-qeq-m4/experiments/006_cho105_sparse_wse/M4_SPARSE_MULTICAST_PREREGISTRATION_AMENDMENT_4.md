# M4 sparse multicast preregistration amendment 4

## Compiled task-symbol selector erratum

**Status: forward-only validator correction; grants no compile or execution authority**

**Document date:** 2026-09-03

## Terminal predecessor

The activated `m4-v2-run-002` campaign, its initial transport attempt, and its
three manual retries are consumed. Attempt 004 used its one SSH connection and
invoked the unchanged run-002 wrapper once. Packaging, activation, claim
creation, and the single WSE-3 compile completed, after which the compiled-tree
audit stopped before materialization. No Fabric Simulator process,
qualification arm, retained timing process, chemistry endpoint, performance
endpoint, or physical WSE-3 execution followed.

The terminal exception named `reduce_mod.f_send_ctrl` and reported that it was
not at exact slot 17. That composite message establishes that at least one of
the five exact symbol predicates failed; it does not establish the symbol's
actual slot. The exact attempt-004 rank-0 ELF and namespace were recorded as
preserved when the attempt terminated, but that remote state has not since
been re-observed. The ELF was not retrieved into the local curated archive, so
this amendment does not claim direct local validation of that exact ELF.

## Exact selector correction

Amendment 1's task IDs and structural predicates were correct, but its four
reduce-task symbol names selected implementation functions in `.text` rather
than the corresponding local task-table trampoline symbols. This amendment
supersedes only those four selector strings:

- `reduce_mod.f_send_ctrl` becomes `trampoline.reduce_mod.f_send_ctrl` at task ID 17.
- `reduce_mod.f_send_data` becomes `trampoline.reduce_mod.f_send_data` at task ID 18.
- `reduce_mod.f_state_entry` becomes `trampoline.reduce_mod.f_state_entry` at task ID 19.
- `reduce_mod.f_lock` becomes `trampoline.reduce_mod.f_lock` at task ID 20.

For each task, the validator still requires exactly one symbol with local
binding 0, function type 2, the `.task_table` section index, value equal to the
task-table base plus `task_id * 16`, and size 16 bytes. Matching is by the exact
fully qualified symbol name. No alias, suffix match, implementation-symbol
fallback, or relaxation of any structural predicate is allowed.

The old auditor was 32,289 bytes with SHA-256
`a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6`.
The corrected auditor is 32,333 bytes with SHA-256
`b517344e5dcaa041740e36f5b2c5306572ba1793ba4d6aca97765a2bce9d712c`.
Replacing the four added `trampoline.` prefixes in the corrected bytes
reconstructs the old bytes exactly.

## Offline evidence and regression boundary

The sealed attempt-004 closure identifies the failure before materialization
and binds the unchanged wrapper, old auditor, compiled rank-0 ELF inventory
identity, and absence of downstream scientific observations. Its verifier
passed against that historical tree before this repair. By design it rejects
the repaired working tree because the current auditor no longer has the old
byte identity; Amendment-4 tests authenticate the corrected bytes separately.
The curated terminal archive remains outside the repository and is bound below
by name, byte length, and digest.

As independent same-SDK schema evidence, 630 authenticated Gate-E program ELFs
were checked across six realizations and 105 ranks. All 4,410 seven-task
assertions passed with the corrected task-table names. The historical
unprefixed selector failed on all 105 realization-2 ELFs. This evidence confirms
the compiler's symbol naming convention; it is not run-002 timing or chemistry
evidence and cannot substitute for the unretrieved attempt-004 ELF.

The regression fixture contains literal facts from the authenticated Gate-E
realization-2 rank-0 ELF. It includes both the seven task-table trampolines and
four unprefixed implementation-function decoys. Tests do not derive fixture
symbols from the validator's expected tuple. They require exact names, mutate
every structural predicate, reject missing and duplicate task symbols, and
prove that even a structurally perfect unprefixed decoy cannot satisfy a
namespaced trampoline selector. When the content-addressed Gate-E archive is
locally available, the test rederives the fixture from its exact ELF member in
memory.

## Preserved science and future boundary

No CSL source, dataset, graph, sparse schedule, communication schedule,
arithmetic, ABI, task ID, color or DSR assignment, arm definition, process
order, endpoint, correctness rule, sample size, statistic, or effect threshold
changes. P remains packed-exact, S remains graph-selective packed-sparse, the
retained order remains `P,S,S,P`, correctness remains mandatory, the primary
statistic remains the median paired difference, and the strong-effect threshold
remains a reduction of at least 5%.

Amendments 1 through 3, their receipts, the active run-002 receipts, run-002
preactivation qualifications, and the consumed run-002 gate and wrapper remain
immutable historical evidence. They are not rewritten or reactivated.

The attempt-004 claim and compiled tree are terminal evidence. They may not be
copied, promoted, retroactively re-audited, or reused in any later campaign.
A run-003 campaign must perform a fresh compile into a fresh compiled tree and
fresh result root.

The next proposed campaign, if separately authorized, requires a fresh
`m4-v2-run-003` namespace, a new inactive Amendment-4 receipt, a new run-003
gate and wrapper, fresh compiler-free qualification, and then a separate
explicit owner activation. Its claim would be
`/home/ubuntu/.waferqeq-m4-v2-run-003.claim` and its result root would be
`results/m4-v2-run-003`. None of those steps is authorized by this document.
This amendment authorizes no network connection, SSH, compile,
materialization, simulator/runtime process, timing, outcome access, retry,
cleanup, overwrite, scope expansion, or physical WSE-3 execution.

<!-- CONTRACT:BEGIN -->
```json
{
  "schema": "waferqeq-m4-preregistration-amendment-4-document-v1",
  "version": 1,
  "document_date_utc": "2026-09-03",
  "document_authority": {
    "network_authorized": false,
    "compile_authorized": false,
    "execution_authorized": false,
    "materialization_authorized": false,
    "fabric_simulator_execution_authorized": false,
    "retained_timing_authorized": false,
    "retry_authorized": false,
    "outcome_access_authorized": false,
    "cleanup_authorized": false,
    "overwrite_authorized": false,
    "scope_expansion_authorized": false,
    "physical_wse3_execution_authorized": false
  },
  "terminal_predecessor": {
    "campaign_id": "m4-v2-run-002",
    "attempt": 4,
    "status": "closed-postclaim-postcompile-compiled-tree-audit-symbol-selector-failure-no-scientific-result",
    "connection_allowance_consumed": "1/1",
    "wrapper_allowance_consumed": "1/1",
    "connection_processes_started": 1,
    "wrapper_invocations": 1,
    "cslc_invocations": 1,
    "claim_created": true,
    "one_shot_science_campaign_consumed": true,
    "machine_global_run002_claim_consumed": true,
    "compile_executed": true,
    "compiled_tree_audit_executed": true,
    "compiled_tree_audit_passed": false,
    "materialization_executed": false,
    "fabric_simulator_executed": false,
    "qualification_executed": false,
    "retained_timing_executed": false,
    "chemistry_outcome_observed": false,
    "performance_outcome_observed": false,
    "scientific_entrypoints_executed": false,
    "scientific_result_exists": false,
    "physical_wse3_executed": false,
    "remote_namespace_recorded_preserved_at_termination": true,
    "remote_state_reobserved_after_termination": false,
    "claim_or_compiled_tree_reuse_allowed": false
  },
  "selector_erratum": {
    "path": "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py",
    "supersedes": "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_1.md reduce-task selector strings only",
    "before": {
      "bytes": 32289,
      "sha256": "a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6",
      "tasks": {
        "reduce_mod.f_send_ctrl": 17,
        "reduce_mod.f_send_data": 18,
        "reduce_mod.f_state_entry": 19,
        "reduce_mod.f_lock": 20
      }
    },
    "after": {
      "bytes": 32333,
      "sha256": "b517344e5dcaa041740e36f5b2c5306572ba1793ba4d6aca97765a2bce9d712c",
      "tasks": {
        "trampoline.reduce_mod.f_send_ctrl": 17,
        "trampoline.reduce_mod.f_send_data": 18,
        "trampoline.reduce_mod.f_state_entry": 19,
        "trampoline.reduce_mod.f_lock": 20
      }
    },
    "structural_predicates": [
      "binding == 0",
      "symbol_type == 2",
      "section_index == task_table.index",
      "symbol.value == task_table.address + task_id * 16",
      "size_bytes == 16"
    ],
    "task_ids_changed": false,
    "predicates_changed": false,
    "exact_fully_qualified_name_required": true,
    "alias_or_fallback_matching_allowed": false,
    "selector_replacements_exactly": 4,
    "reverse_normalization_reconstructs_before_bytes": true
  },
  "evidence": {
    "attempt004_failure_closure": {
      "location_policy": "sibling-of-repository-root",
      "name": "m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json",
      "bytes": 8029,
      "sha256": "1b3db93cce02fc167ee6346a5b14c4d3bbc483320e41971fcc3f52057dc0c281"
    },
    "attempt004_failure_verifier": {
      "location_policy": "sibling-of-repository-root",
      "name": "verify_m4_run002_g16_science_attempt004_failure_closure_v1.py",
      "bytes": 16667,
      "sha256": "8d15ea5476a1dcd1bba8fb807bbc13c30338ce4e8fd17ea8df3840bb8e7e6430"
    },
    "attempt004_curated_terminal_archive": {
      "location_policy": "sibling-of-repository-root",
      "name": "m4-run002-g16-science-attempt004-evidence-v2.tar.gz",
      "bytes": 56867,
      "sha256": "597ef73b2622f21046141893bc6205234373987ced3d8049894a06b37f9b7346"
    },
    "gate_e_archive": {
      "path": "evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz",
      "bytes": 30082067,
      "sha256": "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f",
      "sdk_sha256": "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
    },
    "literal_symbol_fixture": {
      "path": "tests/fixtures/m4_compiled_task_symbols_gate_e_r2_rank0_v1.json",
      "bytes": 2810,
      "sha256": "c17cdf17df99beb9af7b1ed4cc0e373daf75257a5415acf2aa6d60301005ccab",
      "elf_member": "m3-geometry-batching-campaign-v4/compiled/r2/bin/out_0_0.elf",
      "elf_bytes": 86080,
      "elf_sha256": "20d770de3e3871843cb90592a8b34d68af77e9d220f18304117dd1fbe32653ef"
    },
    "offline_regression": {
      "authenticated_program_elfs_checked": 630,
      "corrected_seven_task_assertions_checked": 4410,
      "corrected_assertions_failed": 0,
      "historical_r2_selector_failures": "105/105",
      "attempt004_exact_elf_directly_rechecked": false
    }
  },
  "immutable_history": {
    "base_preregistration": {
      "path": "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION.md",
      "bytes": 6463,
      "sha256": "13a2347c174006b331d712d7b2d32607d8fed481a2fc52d6a408af10dc795001"
    },
    "amendment_1": {
      "path": "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_1.md",
      "bytes": 19898,
      "sha256": "2cabca147c8944c671431cc228f1b3d23e0acfe496c2be879008325220f8d578"
    },
    "amendment_1_freeze": {
      "path": "provenance/protocol_freezes/m4_sparse_multicast_amendment_1_freeze_v1.json",
      "bytes": 3646,
      "sha256": "00cf45e680d0baa803baeae5bcd75973506ad3a58daab6d9c05183bec55fc3f0"
    },
    "amendment_2": {
      "path": "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md",
      "bytes": 11464,
      "sha256": "57e76961de9d0aa961792667e0c1fcdd22538300af18d210c56abedbedc33889"
    },
    "amendment_2_freeze": {
      "path": "provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json",
      "bytes": 3393,
      "sha256": "93e579793a39d7fb49d89ade73caf9b6029db49c75c2e48273d25c0116d2be5b"
    },
    "amendment_3": {
      "path": "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md",
      "bytes": 8468,
      "sha256": "29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327"
    },
    "amendment_3_active_receipt": {
      "path": "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json",
      "bytes": 5329,
      "sha256": "6df08c80c370e9320520ad2fa257e1c1862c4da4a068501788e12c81d60d9e2e"
    },
    "run002_activation_repair_receipt": {
      "path": "provenance/protocol_freezes/m4_sparse_multicast_run002_activation_repair_v1.json",
      "bytes": 10035,
      "sha256": "1b8add0aa570e02aa39a919b60687acc0d8eac86da700e83cc760ed3ffda3106"
    },
    "run002_preactivation_v6": {
      "path": "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json",
      "bytes": 29374,
      "sha256": "9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212"
    },
    "run002_preactivation_v7": {
      "path": "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json",
      "bytes": 31640,
      "sha256": "ded182fff426f03cbd32cb2a0dffcb0b4c75c452f8955450be062e3834dd124c"
    },
    "run002_gate": {
      "path": "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
      "bytes": 128557,
      "sha256": "553d4df909422c6b9099f0ab3121e8e39a09ee3095a2171ac69966a900dcc3e8"
    },
    "run002_wrapper": {
      "path": "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
      "bytes": 121648,
      "sha256": "768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283"
    }
  },
  "scientific_contract_unchanged": {
    "arms": {
      "P": "packed_exact",
      "S": "packed_sparse"
    },
    "control_denominator": "same-image-P",
    "retained_process_order": ["P", "S", "S", "P"],
    "primary_difference": "D_r = C_S,r - C_P,r",
    "primary_statistic": "median_r(D_r)",
    "directional_support": "median_r(D_r) < 0 and every retained D_r < 0",
    "correctness_mandatory": true,
    "strong_effect_threshold_percent": 5
  },
  "future_campaign": {
    "status": "next-proposed-campaign-if-separately-authorized",
    "campaign_id": "m4-v2-run-003",
    "machine_global_claim": "/home/ubuntu/.waferqeq-m4-v2-run-003.claim",
    "results_root": "results/m4-v2-run-003",
    "fresh_namespace_required": true,
    "fresh_authoritative_compile_and_compiled_tree_required": true,
    "attempt004_claim_or_compiled_tree_salvage_allowed": false,
    "attempt004_artifacts_promotable": false,
    "automatic_retry_authorized": false,
    "activation_receipt_path": "provenance/protocol_freezes/m4_sparse_multicast_amendment_4_freeze_v1.json",
    "activation_gate_path": "experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py",
    "wrapper_path": "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run003.sh",
    "preactivation_qualification_path": "provenance/qualifications/m4_sparse_multicast_run003_preactivation_v1.json",
    "inactive_amendment_4_receipt_required": true,
    "fresh_gate_and_wrapper_required": true,
    "fresh_compiler_free_qualification_required": true,
    "separate_explicit_owner_activation_required": true,
    "currently_authorized": false
  },
  "nonclaims": {
    "attempt004_exact_elf_passes_corrected_audit": false,
    "run003_ready": false,
    "run003_authorized": false,
    "timing_observed": false,
    "chemistry_outcome_observed": false,
    "performance_outcome_observed": false,
    "physical_wse3_executed": false
  }
}
```
<!-- CONTRACT:END -->
