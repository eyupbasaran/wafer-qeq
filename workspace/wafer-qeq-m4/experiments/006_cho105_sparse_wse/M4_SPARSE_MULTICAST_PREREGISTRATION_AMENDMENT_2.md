# M4 sparse multicast preregistration amendment 2

**Status: prospective protocol document; grants no authority by itself; current authority comes only from the separately bound receipt**

**Document date:** 2026-08-16

This prospective, outcome-free repair closes a governance linkage defect found before the first M4 compile. Amendment 1 and its machine-readable freeze receipt were not included in the wrapper's governed source list or retained-invocation references even though Amendment 1 required them to be bound. No M4 compiler, Fabric Simulator, runtime, timing, chemistry, performance, or physical-WSE observation was accessed while preparing this repair.

The scientific experiment is unchanged: one compiled image compares packed-exact P with graph-selective packed-sparse S, uses fresh processes in the fixed P,S,S,P order, and evaluates paired S-minus-P cycle differences. The 5% strong-effect threshold and all numerical correctness gates remain unchanged. Historical M3 remains context only and is not the causal denominator.

This amendment adds four procedural protections: all preregistration/amendment/freeze bytes enter both manifests and every retained invocation; an independently tested activation gate fails before a campaign namespace is created unless a separate owner-authorized receipt enables compilation and simulator execution; the focused JUnit gate includes the governance tests; and stale wording/hash duplication is removed from the host record and ABI.

A final pre-compile audit found replay, custody, and byte-race gaps in the inactive candidate. This amendment therefore also requires the active receipt to bind the refreshed compiler-free qualification; validates one compiler process, two timer-free qualification arm processes plus aggregate/verification, and four retained arm processes plus aggregate/verification; fixes campaign ID `m4-v2-run-001`; binds the approved VM and SDK launchers; proves the Git G→Q→A custody chain; snapshots strict governance JSON; repeats the identical gate immediately before compilation; and atomically creates the fixed host-global claim `/home/ubuntu/.waferqeq-m4-v2-run-001.claim`. Any appearance of that claim consumes run-001. Deletion, rename, reuse, retry, or scope expansion is forbidden without new owner authorization and a new frozen amendment.

This document never grants execution authority. During repair qualification the separately bound receipt is inactive; only an explicit pre-outcome owner decision may make that receipt active. The wrapper treats the receipt as the sole current authority and must stop before consuming the global claim or invoking the compiler whenever the receipt is inactive or inconsistent.

<!-- CONTRACT:BEGIN -->
```json
{
    "schema":  "waferqeq-m4-preregistration-amendment-2-document-v1",
    "version":  1,
    "document_date_utc":  "2026-08-16",
    "document_authority":  {
                               "compile_authorized":  false,
                               "execution_authorized":  false,
                               "observations_recorded":  false,
                               "current_authority_source":  "provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json"
                           },
    "scientific_contract":  {
                                "arms":  {
                                             "P":  "packed_exact",
                                             "S":  "packed_sparse"
                                         },
                                "control_denominator":  "same-image-P",
                                "fixed_process_order":  [
                                                            "P",
                                                            "S",
                                                            "S",
                                                            "P"
                                                        ],
                                "primary_difference":  "D_r = C_S,r - C_P,r",
                                "primary_statistic":  "median_r(D_r)",
                                "directional_support":  "median_r(D_r) \u003c 0 and every retained D_r \u003c 0",
                                "strong_effect_threshold_percent":  5
                            },
    "repair_scope":  {
                         "bind_amendment_1_and_freeze":  true,
                         "bind_amendment_2_and_activation_receipt":  true,
                         "retained_invocations_copy_and_verify_governance":  true,
                         "fail_closed_activation_before_campaign_namespace":  true,
                         "focused_gate_includes_governance_tests":  true,
                         "same_image_control_wording_corrected":  true,
                         "stale_abi_hash_table_removed":  true,
                         "one_shot_campaign_namespace_fixed":  "m4-v2-run-001",
                         "activation_gate_validates_exact_execution_scope":  true,
                         "preactivation_qualification_bound_and_retained":  true,
                         "strict_single_read_json_snapshots":  true,
                         "git_g_q_a_custody_verified":  true,
                         "gate_snapshot_rechecked_before_compile":  true,
                         "fixed_host_global_claim":  "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
                         "sdk_launcher_and_host_identity_pinned":  true,
                         "physical_wse3_execution_forbidden":  true
                     },
    "activation_receipt":  {
                               "path":  "provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json",
                               "separate_explicit_owner_approval_required":  true,
                               "required_true_flags":  [
                                                           "owner_review_completed",
                                                           "procedural_repair_bytes_frozen",
                                                           "compile_authorized",
                                                           "materialization_authorized",
                                                           "fabric_simulator_execution_authorized",
                                                           "retained_timing_authorized",
                                                           "outcome_access_authorized"
                                                       ],
                               "physical_wse3_execution_authorized_must_remain_false":  true,
                               "exact_one_shot_execution_scope_required":  true,
                               "preactivation_qualification_path":  "provenance/qualifications/m4_sparse_multicast_one_shot_repair_v1.json",
                               "fixed_campaign_id":  "m4-v2-run-001",
                               "automatic_retry_authorized":  false
                           },
    "source_bindings":  {
                            "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION.md":  "13a2347c174006b331d712d7b2d32607d8fed481a2fc52d6a408af10dc795001",
                            "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_1.md":  "2cabca147c8944c671431cc228f1b3d23e0acfe496c2be879008325220f8d578",
                            "provenance/protocol_freezes/m4_sparse_multicast_amendment_1_freeze_v1.json":  "00cf45e680d0baa803baeae5bcd75973506ad3a58daab6d9c05183bec55fc3f0",
                            "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_DESIGN.md":  "03d961a356ce2a4069ee8b1cf02615238211aaa1f85324105d1e0eb262a0efce",
                            "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_ABI.md":  "dca7ab2241d7f8cbb3ed5fa05c25b4e17ee17fcd6e8f60b72ea7a99c463cfaeb",
                            "experiments/006_cho105_sparse_wse/M4_IMPLEMENTATION_LEDGER.md":  "1127a05b31f5d73d167f3607a2c368a48005c3550f3a075c6e20477e4f807ec4",
                            "experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl":  "a825887cf87d51b223c9d55121822b899eeebfe4921d173c12e5e0996307e701",
                            "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl":  "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012",
                            "experiments/006_cho105_sparse_wse/m4_sparse_schedule.py":  "4134b11320440d42d345d795a17a2c145cf6e81930ac50633d7ef6c8c4851ac3",
                            "experiments/006_cho105_sparse_wse/m4_device_contract.py":  "815f8872c1c3d26fe43e35ff665e4d861c30c8f03967e4439a87d3d5ff708d40",
                            "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py":  "a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6",
                            "experiments/006_cho105_sparse_wse/m4_activation_gate.py":  "38156884035c52878ebb73eb3b6a0f67077b238c77732810b6371ef4adcfe30f",
                            "experiments/006_cho105_sparse_wse/run_m4_sparse_multicast.py":  "bd40980d4da2e767c9344878ef2b4b04bb96847b6325e11b389c3bd9d1b4878f",
                            "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast.sh":  "cbb4ea1ff148faa4c6733253137fb3655d89db325b0ecfb8e81a8dccaa4f15e5",
                            "experiments/016_generic_csl_backend/compiler_facts_v2.py":  "c8af884a1f98ea6948228a7b137f789ae8a1e14eb33e253400f9a5967c1fade0",
                            "tests/test_experiment016_compiler_facts_v2.py":  "ffdf10e2e592777071050a5051b65c2605ef1b7ba61674cdff91379f7629d9cf",
                            "tests/test_experiment006_m4_sparse_multicast.py":  "3ac6ab655415ecc8b4dbfd1a7cc1fa85ed544129409021817fcd54d75ac99448",
                            "tests/test_experiment006_m4_device_contract.py":  "a8a8526251979414238c2ae14b26b31f8ddef2f6297dd63b12622c71cb53aaca",
                            "tests/test_experiment006_m4_csl_source.py":  "916c7f727562cf64e675b4c7f655b970c55213cfbf82a9050954115c884dd512",
                            "tests/test_experiment006_m4_runner.py":  "840ef5407595708840de69f2d28931437771d4eb90c6160c02569da1a70bc6b9",
                            "tests/test_experiment006_m4_wrapper.py":  "f09836a1666aa052cb4f639396d129059c028ba7f143e34d497672aad2e51d26",
                            "tests/test_experiment006_m4_compile_audit.py":  "9eedd5b536050d4f27f005f8e9095741e022b1a3916987b132ad10b4a5d986b5",
                            "tests/test_experiment006_m4_preregistration_amendment_1.py":  "d3c9c9a1bb3c658f771e145eb872a2c466f803ce4f3850dee83d0f0586f32c3c",
                            "tests/test_experiment006_m4_preregistration_amendment_2.py":  "23a659f0dc7efe4d9d7b27811a7d9e0c8ebdf2da6a713fd267859712c5122c97",
                            "tests/test_experiment006_m4_activation_gate.py":  "22e189480a2bd2ca672aa6cf37c8c235154cd327780df0a62a59fbe2a1922cb7"
                        },
    "nonclaims":  {
                      "compiler_executed":  false,
                      "simulator_executed":  false,
                      "runtime_materialized":  false,
                      "timing_observed":  false,
                      "chemistry_outcome_observed":  false,
                      "performance_outcome_observed":  false,
                      "physical_wse3_executed":  false
                  }
}
```
<!-- CONTRACT:END -->