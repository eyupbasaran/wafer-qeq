# M4 sparse multicast preregistration amendment 1 candidate

**Status: owner-review-pending; not frozen; not evidence**

**Candidate date:** 2026-07-28

This is a non-production, outcome-free amendment candidate. It records no M4
compiler observation, simulator observation, timing, scientific outcome, or
production-readiness finding. It authorizes no compile, materialization,
simulator execution, retained timing, or promotion of an existing artifact.
Owner review and an explicit pre-outcome freeze would be required before this
candidate could govern a campaign.

The frozen base preregistration remains the scientific authority. This
candidate changes only fail-closed procedure and provenance. In particular,
it does not change either arm, the same-image P denominator, the `P,S,S,P`
order, any endpoint, hypothesis, threshold, inclusion rule, or interpretation
boundary.

## Candidate byte bindings

The machine-readable contract below binds the current candidate inputs. A
binding identifies bytes; it is not evidence that those bytes compiled or ran.
The private CHO105 payloads and SDK image are named only by restricted path and
SHA-256. The dataset payloads remain excluded from public source distribution.
Every future governed campaign would have to re-hash the real files before
doing any work.

## Scientific inheritance

P remains the packed-exact arm from the one common V2 image. M3 is historical
context and is never the causal denominator. S remains the packed-sparse arm.
For each fresh matched replication,
`D_r = C_S,r - C_P,r`; the primary statistic remains `median_r(D_r)`.
Directional support still requires every retained `D_r < 0` and the median
strictly below zero.

The inherited secondary facts and hypotheses are unchanged: source-derived
payload word-hops are 21,840 for P and 12,576 for S (42.4176% lower for S);
proposed packed DSR operations are 2,100 for P and 2,017 for S (3.9524% lower
for S), conditional on exactly one `2*k` move per nonempty vertical mask; and
total exchange-plus-SpMV cycles use the same signed paired difference.
Per-stage timestamp diagnostics remain descriptive. Correctness remains
mandatory. Full-PCG progression still additionally requires the median S
exchange-plus-SpMV cycles to be no greater than P. A reduction of at least 5%
is still the preregistered strong CHO105 effect; a smaller positive result
still requires a separately preregistered scale study before a performance
claim.

## Candidate procedural amendment

Before any future governed campaign, the wrapper must pass Linux `bash -n`,
the shared parser test plus six M4 modules must produce a nonempty JUnit report with zero
errors, failures, and skips, and all bound bytes must match. The only allowed
dataset directory is the repository-default restricted CHO105 directory.

Before the dependency gate or compile, a complete pre-compile source-input
manifest must bind the source/test closure, all three real dataset payloads,
the SDK image, and its three launchers. It must be byte-verified and
regenerated identically at every declared custody boundary; its identity and
entry count must be recorded by the independent compile-audit receipt.

A compile-facing calibration is nonpromotable: it must use a separate fresh
root, cannot be materialized or executed, cannot produce or retain timing, and
cannot donate any file to a governed campaign. Any observed compiler-schema
mismatch stops the attempt and requires another owner-frozen, pre-outcome
amendment before a fresh compile.

The authoritative compile must record its NUL-delimited argv and pass the
independent compile-only audit before any `SdkRuntime` materialization. The
audit must bind exact `out.json` parameters, the exact RPC ledger, the full
compile-tree manifest and root hash, exactly 105 WSE-3 program ELFs, exposed
placement/task/queue/color/UT/DSR/static-address-space facts, and the audit's
explicit nonclaims. Compiler output is not treated as proof of runtime
semantics.

The governed campaign root and every retained invocation root must be new and
initially empty. The compile-audit receipt must be hashed into the immutable
pre-run manifest before retained timing. Every constructed `SdkRuntime` must
be stopped from a `finally` path on success or failure. These are candidate
requirements, not claims that a campaign is ready or that any gate has run.

<!-- CONTRACT:BEGIN -->
```json
{
  "authority": {
    "compile_authorized": false,
    "evidence": false,
    "execution_authorized": false,
    "frozen": false,
    "observations_recorded": false,
    "owner_review_pending": true,
    "production": false,
    "readiness_claimed": false
  },
  "base_preregistration": {
    "path": "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION.md",
    "sha256": "13a2347c174006b331d712d7b2d32607d8fed481a2fc52d6a408af10dc795001"
  },
  "candidate_date": "2026-07-28",
  "compiler_contract": {
    "authoritative_argv_template": [
      "<resolved-CSLC>",
      "./experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl",
      "--arch=wse3",
      "--fabric-dims=22,9",
      "--fabric-offsets=4,1",
      "--params=width:15,height:7,N:105,MAX_DEGREE:66,REDUCE_COLOR_ID:8",
      "--memcpy",
      "--channels=1",
      "--width-west-buf=0",
      "--width-east-buf=0",
      "-o",
      "<fresh-campaign-root>/compiled-v2",
      "--out-routes"
    ],
    "calibration_compile": {
      "allowed_purpose": "compiler-schema inspection only",
      "artifact_reuse_or_copy_allowed": false,
      "governed_campaign_root_allowed": false,
      "materialization_allowed": false,
      "nonpromotable": true,
      "retained_timing_allowed": false,
      "runtime_execution_allowed": false,
      "separate_fresh_root_required": true
    },
    "compile_only_audit": {
      "authenticated_facts_required": {
        "elf_machine_wse3": true,
        "exchange_neighbor_color_routes_0_through_7_exact": true,
        "exchange_queue_words_exact": true,
        "fabric_dimensions_22x9": true,
        "fabric_offset_4x1": true,
        "minimum_static_address_space_headroom_30_percent": true,
        "pre_compile_source_input_manifest_bound": true,
        "program_elf_set_15x7": true,
        "required_dsr_symbols_1_2_3_present": true,
        "rpc_export_ledger_exact": true,
        "task_slots_14_through_20_exact": true,
        "ut_2_unblocked": true
      },
      "before_any_materialization": true,
      "complete_tree": {
        "all_regular_files_hashed": true,
        "audit_must_not_change_tree": true,
        "generated_support_files_allowed_before_audit": false,
        "manifest_line_format": "<sha256>  ./<relative-posix-path>\\n",
        "manifest_sha256_required": true,
        "symlinks_allowed": false
      },
      "execution_surface_allowed": false,
      "explicit_nonclaims_required": {
        "compiler_resource_report_observed": false,
        "compiler_stdout_route_table_contract_calibrated": false,
        "dsr_semantics_authenticated": false,
        "fabric_simulator_execution_observed": false,
        "loaded_image_task_binding_authenticated": false,
        "physical_wse3_execution_observed": false,
        "reduce_color_8_route_semantics_authenticated": false,
        "reduce_or_memcpy_route_semantics_authenticated": false,
        "runtime_used_local_memory_measured": false
      },
      "independent_from_wrapper_and_runner": true,
      "receipt_path": "records/m4-compiled-v2-audit.json",
      "receipt_status_if_successful": "compile-only-audit-passed"
    },
    "elf_contract": {
      "blocked_ut_2": false,
      "color_ids_exact": [
        0,
        1,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        21,
        22,
        23
      ],
      "dsr_lowmeminit_symbol_ids_required": [
        1,
        2,
        3
      ],
      "expected_count": 105,
      "expected_ranks": "0..104 exactly",
      "fabric_dimensions": [
        22,
        9
      ],
      "fabric_offsets": [
        4,
        1
      ],
      "local_memory_limit_bytes": 49152,
      "machine": "WSE3",
      "minimum_headroom_ppm": 300000,
      "path_pattern": "bin/out_<rank>_0.elf",
      "physical_coordinate": "[4 + rank % 15, 1 + rank // 15]",
      "queue_contract": {
        "directional_queue_ids": [
          3,
          4,
          5,
          6
        ],
        "directional_words_follow_exact_parity_color_contract": true,
        "synchronization_input_words_queue_2": [
          72,
          16
        ],
        "synchronization_output_word_queue_2": 128
      },
      "route_roles_exact": [
        "recv_west",
        "send_east",
        "recv_east",
        "send_west",
        "recv_south",
        "send_north",
        "recv_north",
        "send_south"
      ],
      "source_filename": "./pe_m4_sparse_multicast_v2.csl",
      "task_table": {
        "alloc_and_exec_flags_required": true,
        "size_bytes": 1024,
        "slot_size_bytes": 16,
        "tasks": {
          "trampoline.exchange_recv_task": 15,
          "trampoline.exchange_send_task": 14,
          "reduce_mod.f_lock": 20,
          "reduce_mod.f_send_ctrl": 17,
          "reduce_mod.f_send_data": 18,
          "reduce_mod.f_state_entry": 19,
          "trampoline.exchange_stage_task": 16
        }
      },
      "unexpected_root_program_elf_allowed": false
    },
    "out_json_exact": {
      "colors": {},
      "params": {
        "MAX_DEGREE": "66",
        "N": "105",
        "REDUCE_COLOR_ID": "8",
        "height": "7",
        "width": "15"
      }
    },
    "source_manifest_contract": {
      "audit_receipt_fields": [
        "path",
        "sha256",
        "size_bytes",
        "entry_count"
      ],
      "bound_in_pre_run_manifest": true,
      "contents": [
        "exact pre_run_sources array",
        "all experiments/006_cho105_sparse_wse/third_party files",
        "all src/waferqeq files",
        "all tests files",
        "dataset manifest.json, arrays.npz, and source-evidence.npz",
        "SDK image, CS_PYTHON, CSLC, and SDK_DEBUG_SHELL"
      ],
      "created_before_focused_tests_and_compile": true,
      "format": {
        "duplicate_paths_allowed": false,
        "lf_terminated_strict_utf8": true,
        "max_bytes": 4194304,
        "nonempty": true,
        "safe_paths_only": true,
        "sha256sum_lines_only": true,
        "symlink_manifest_allowed": false
      },
      "passed_to_compile_audit": true,
      "path": "<fresh-campaign-root>/logs/PRE_COMPILE_SOURCE_INPUTS.sha256",
      "regenerated_byte_equal_at": [
        "initial",
        "before-compile",
        "after-compile-audit",
        "before-qualification",
        "after-qualification",
        "before-pre-run-freeze"
      ],
      "sha256_check_strict_at_every_gate": true
    },
    "recorded_argv_file": {
      "empty_arguments_allowed": false,
      "encoding": "UTF-8",
      "path": "compiled-v2/compile-command.argv0",
      "terminator": "NUL after every argument"
    },
    "rpc_contract": {
      "function_exports": {
        "enable_timer": {
          "inputs": [],
          "return_type": "void"
        },
        "exchange_spmv_packed_exact": {
          "inputs": [],
          "return_type": "void"
        },
        "exchange_spmv_packed_sparse": {
          "inputs": [],
          "return_type": "void"
        },
        "reference_timestamps": {
          "inputs": [],
          "return_type": "void"
        },
        "reset_and_validate": {
          "inputs": [
            {
              "name": "selected_arm",
              "type": "i16"
            }
          ],
          "return_type": "void"
        },
        "sync": {
          "inputs": [],
          "return_type": "void"
        }
      },
      "id_policy": "unique exact integer in 1..2147483647",
      "variable_exports": {
        "ap_local": "[*]f32",
        "columns": "[*]u32",
        "diag": "[*]f32",
        "exchange_time_words": "[*]u16",
        "exchange_vector": "[*]f32",
        "local_pair": "[*]f32",
        "path_audit": "[*]u32",
        "precheck_status": "[*]u32",
        "row_length": "[*]u32",
        "schedule_tag": "[*]u32",
        "sparse_recv_from_north_masks": "[*]u32",
        "sparse_recv_from_south_masks": "[*]u32",
        "sparse_send_north_masks": "[*]u32",
        "sparse_send_south_masks": "[*]u32",
        "sparse_x_max_row": "[*]u32",
        "sparse_x_min_row": "[*]u32",
        "status": "[*]u32",
        "time_ref": "[*]u16",
        "time_words": "[*]u16",
        "values": "[*]f32"
      }
    },
    "schema_mismatch_policy": {
      "affected_attempt_may_continue": false,
      "fresh_authoritative_compile_required_after_freeze": true,
      "new_owner_frozen_pre_outcome_amendment_required": true,
      "posthoc_validator_weakening_allowed": false
    }
  },
  "external_byte_bindings": {
    "dataset": {
      "default_directory": "data/generated/lammps-reaxff-cho105-exact-v1",
      "directory_override_allowed": false,
      "payloads": {
        "arrays.npz": "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83",
        "manifest.json": "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b",
        "source-evidence.npz": "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"
      },
      "preflight_rehash_real_payloads": true,
      "public_source_policy": "excluded-from-public-source",
      "symlinks_allowed": false
    },
    "sdk_image": {
      "path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif",
      "preflight_rehash_real_payload": true,
      "sha256": "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a",
      "symlink_allowed": false
    }
  },
  "pre_execution_gates": {
    "focused_pytest": {
      "junit_acceptance": {
        "errors": 0,
        "failures": 0,
        "nonempty_testcase_set": true,
        "skipped": 0
      },
      "junit_path": "records/focused-tests.junit.xml",
      "modules_in_exact_order": [
        "tests/test_experiment016_compiler_facts_v2.py",
        "tests/test_experiment006_m4_sparse_multicast.py",
        "tests/test_experiment006_m4_device_contract.py",
        "tests/test_experiment006_m4_csl_source.py",
        "tests/test_experiment006_m4_runner.py",
        "tests/test_experiment006_m4_wrapper.py",
        "tests/test_experiment006_m4_compile_audit.py"
      ],
      "pytest_prefix": [
        "<bound-CS_PYTHON>",
        "-B",
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider"
      ],
      "verification_command": [
        "<bound-CS_PYTHON>",
        "-B",
        "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py",
        "--verify-junit",
        "<fresh-campaign-root>/records/focused-tests.junit.xml"
      ]
    },
    "linux_bash_syntax": {
      "argv": [
        "bash",
        "-n",
        "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast.sh"
      ],
      "before_wrapper_execution": true,
      "exit_code_required": 0,
      "linux_required": true
    }
  },
  "procedural_contract": {
    "campaign": {
      "audit_receipt_bound_in_pre_run_manifest": true,
      "audit_receipt_path": "records/m4-compiled-v2-audit.json",
      "pre_compile_source_manifest_bound_in_audit_receipt": true,
      "pre_compile_source_manifest_bound_in_pre_run_manifest": true,
      "compiled_tree_root_hash_bound_in_pre_run_manifest": true,
      "fresh_initially_empty_campaign_root": true,
      "fresh_initially_empty_retained_roots": true,
      "pre_run_manifest_frozen_after_qualification_before_retained_timing": true,
      "preregistration_and_frozen_amendment_bound_in_pre_run_manifest": true,
      "reuse_or_overwrite_allowed": false
    },
    "runtime_cleanup": {
      "stop_attempted_exactly_once_if_runtime_constructed": true,
      "stop_in_finally": true,
      "stop_on_load_run_memcpy_launch_or_validation_failure": true,
      "stop_on_success": true
    }
  },
  "schema": "waferqeq-m4-preregistration-amendment-1-candidate-v1",
  "scientific_contract": {
    "arms": {
      "P": "packed_exact",
      "S": "packed_sparse"
    },
    "control_denominator": {
      "historical_m3_substitution_allowed": false,
      "same_compiled_image_required": true,
      "value": "P"
    },
    "fixed_process_order": [
      "P",
      "S",
      "S",
      "P"
    ],
    "primary": {
      "difference": "D_r = C_S,r - C_P,r",
      "directional_support": "median_r(D_r) < 0 and every retained D_r < 0",
      "endpoint": "corrected exchange-only cycles",
      "statistic": "median_r(D_r)"
    },
    "progression": {
      "correctness_mandatory": true,
      "full_pcg_requires_all_exchange_differences_negative": true,
      "full_pcg_requires_median_total_s_no_greater_than_p": true,
      "strong_cho105_exchange_reduction_percent_at_least": 5.0
    },
    "secondary": {
      "packed_dsr_operations": {
        "P": 2100,
        "S": 2017,
        "conditional_on_one_2k_move_per_nonempty_vertical_mask": true,
        "reduction_percent": 3.9524
      },
      "payload_word_hops": {
        "P": 21840,
        "S": 12576,
        "classification": "source-derived topology fact; not a measured endpoint",
        "reduction_percent": 42.4176
      },
      "per_stage_timestamps": "descriptive only",
      "total_exchange_plus_spmv": "same signed paired difference S minus P"
    }
  },
  "source_byte_bindings": {
    "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_ABI.md": "9821fdb04c29d8edd0db7c5cf2d54a41646ea0de8b43630450856ba291615b8b",
    "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast.sh": "ffaf4667d0107a3653e542af7ac16ae254456b0ec86c5a9c4aa349daf9f8747d",
    "experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl": "a825887cf87d51b223c9d55121822b899eeebfe4921d173c12e5e0996307e701",
    "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py": "a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6",
    "experiments/006_cho105_sparse_wse/m4_device_contract.py": "815f8872c1c3d26fe43e35ff665e4d861c30c8f03967e4439a87d3d5ff708d40",
    "experiments/006_cho105_sparse_wse/m4_sparse_schedule.py": "7ac2b769b1ca13fe082581cf2585a7858035841071ad57bff4e9202def2c7a57",
    "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl": "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012",
    "experiments/006_cho105_sparse_wse/run_m4_sparse_multicast.py": "bd40980d4da2e767c9344878ef2b4b04bb96847b6325e11b389c3bd9d1b4878f",
    "experiments/016_generic_csl_backend/compiler_facts_v2.py": "c8af884a1f98ea6948228a7b137f789ae8a1e14eb33e253400f9a5967c1fade0",
    "tests/test_experiment006_m4_compile_audit.py": "9eedd5b536050d4f27f005f8e9095741e022b1a3916987b132ad10b4a5d986b5",
    "tests/test_experiment006_m4_csl_source.py": "916c7f727562cf64e675b4c7f655b970c55213cfbf82a9050954115c884dd512",
    "tests/test_experiment006_m4_device_contract.py": "a8a8526251979414238c2ae14b26b31f8ddef2f6297dd63b12622c71cb53aaca",
    "tests/test_experiment006_m4_runner.py": "840ef5407595708840de69f2d28931437771d4eb90c6160c02569da1a70bc6b9",
    "tests/test_experiment006_m4_sparse_multicast.py": "3ac6ab655415ecc8b4dbfd1a7cc1fa85ed544129409021817fcd54d75ac99448",
    "tests/test_experiment006_m4_wrapper.py": "f237692e2e80edc9d6c6ca4640ea005e46d34383ab1c6e49e9e768f3bfcf2bb7",
    "tests/test_experiment016_compiler_facts_v2.py": "bd2fa67178ad15b545e18fdab1854d72036f39149c153c4fe851ff9581aabb7c"
  }
}
```
<!-- CONTRACT:END -->

## Promotion rule

Promotion, if the owner chooses it, must be a distinct pre-outcome act that
records the freeze date and resulting amendment SHA-256. Until then, this file
is review material only and must not be cited as evidence or as authorization
to continue an affected attempt.
