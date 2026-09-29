$source = Join-Path $PSScriptRoot "wafer-qeq-g1-v2/tests/test_experiment016_d0_source_controls.py"
$target = Join-Path $PSScriptRoot "d0-source-controls-v3.tmp.py"
$text = [IO.File]::ReadAllText($source)
$lf = [char]10

function Replace-Exact([string]$old, [string]$new) {
    if (-not $script:text.Contains($old)) {
        throw "missing exact source block: $old"
    }
    $script:text = $script:text.Replace($old, $new)
}

Replace-Exact `
    "    assert len(ALLOWLIST) == 21" `
    "    assert len(ALLOWLIST) == 26"

$oldManifest = @'
    assert len(records) == 240
    assert module.verify_workspace(ROOT, payload) == {
        "entry_count": len(records),
        "raw_sha256": hashlib.sha256(payload).hexdigest(),
        "records_sha256": header["records_sha256"],
        "size_bytes": len(payload),
    }
'@ -replace "`r`n", "`n"
$newManifest = @'
    assert len(records) == 245
    expected_summary = {
        "entry_count": len(records),
        "raw_sha256": hashlib.sha256(payload).hexdigest(),
        "records_sha256": header["records_sha256"],
        "size_bytes": len(payload),
    }
    if os.name == "posix":
        assert module.verify_workspace(ROOT, payload) == expected_summary
    else:
        rebuilt, _rebuilt_header = module.build_manifest_bytes(
            ROOT,
            contract_path=CONTRACT_PATH,
            manifest_path=MANIFEST_PATH,
        )
        _live_header, live_records = module.parse_manifest_bytes(rebuilt)
        frozen_by_path = {record["path"]: record for record in records}
        live_by_path = {record["path"]: record for record in live_records}
        assert set(frozen_by_path) == set(live_by_path)
        mode_differences = []
        for path in sorted(frozen_by_path):
            frozen = frozen_by_path[path]
            live = live_by_path[path]
            assert frozen["sha256"] == live["sha256"]
            assert frozen["size_bytes"] == live["size_bytes"]
            if frozen["mode"] != live["mode"]:
                mode_differences.append((path, frozen["mode"], live["mode"]))
        assert mode_differences == [
            ("tools/exp016_cslc_version_probe_v1", "100755", "100644")
        ]
'@ -replace "`r`n", "`n"
Replace-Exact $oldManifest $newManifest

$failureTest = @'

def test_d0_v2_hosted_pretag_failure_record_is_canonical_closed_and_bound():
    payload = V2_FAILURE_RECORD.read_bytes()
    assert payload and b"\r" not in payload and payload.endswith(b"\n")
    assert len(payload) == V2_FAILURE_RECORD_SIZE_BYTES
    assert hashlib.sha256(payload).hexdigest() == V2_FAILURE_RECORD_SHA256
    record = json.loads(
        payload.decode("ascii"),
        object_pairs_hook=_strict_object,
        parse_constant=lambda item: (_ for _ in ()).throw(ValueError(item)),
    )
    assert payload == _canonical(record) + b"\n"
    assert set(record) == {
        "authorization",
        "campaign",
        "claim_boundary",
        "controls",
        "diagnosis",
        "disposition",
        "github_actions",
        "recorded_at_utc",
        "result",
        "schema",
        "version",
    }
    assert record["schema"] == (
        "waferqeq.exp016.d0-source-v2-hosted-pretag-failure-record.v1"
    )
    assert record["version"] == 1
    assert record["authorization"] == {name: False for name in AUTHORITY}
    assert record["campaign"] == {
        "branch": "agent/private-d0-exp016-source-v2",
        "branch_ref_pushed": True,
        "commit": V2_COMMIT,
        "commit_parent": V1_COMMIT,
        "commit_parent_tree": V1_TREE,
        "intended_qualification_tag": "private-d0-exp016-qualified-v2",
        "intended_source_tag": "private-d0-exp016-source-v2",
        "qualification_tag_ref_pushed": False,
        "source_tag_ref_pushed": False,
        "tree": V2_TREE,
    }

    controls = record["controls"]
    for role, path in (
        ("contract", V2_CONTRACT),
        ("source_manifest", V2_MANIFEST),
    ):
        binding = controls[role]
        assert binding["path"] == path.relative_to(ROOT).as_posix()
        assert binding["sha256"] == _sha256(path)
        assert binding["size_bytes"] == path.stat().st_size
    for role, path in (
        ("pretag", V2_PRETAG_WORKFLOW),
        ("tagged", V2_WORKFLOW),
    ):
        binding = controls["workflows"][role]
        assert binding["path"] == path.relative_to(ROOT).as_posix()
        assert binding["sha256"] == _sha256(path)
        assert binding["size_bytes"] == path.stat().st_size
    assert controls["protocol"] == {
        "path": (
            "experiments/016_generic_csl_backend/"
            "D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
        ),
        "sha256": "a366f07584b3a67bada472212a07fb894024648f963af918e2be1c81a80caebf",
        "size_bytes": 12_249,
    }

    actions = record["github_actions"]
    run = actions["run"]
    assert actions["sole_campaign_run_count"] == 1
    assert actions["total_job_count"] == 3
    assert actions["total_artifact_count"] == 3
    assert run["id"] == 30_485_832_444
    assert run["workflow_id"] == 323_236_909
    assert run["check_suite_id"] == 82_647_237_874
    assert run["run_attempt"] == 1
    assert run["previous_attempt_url"] is None
    assert run["status"] == "completed" and run["conclusion"] == "failure"
    assert run["head_branch"] == "agent/private-d0-exp016-source-v2"
    assert run["head_sha"] == V2_COMMIT

    expected_jobs = {
        1: (90_691_122_630, 1_000_000_264),
        2: (90_691_122_660, 1_000_000_263),
        3: (90_691_122_511, 1_000_000_262),
    }
    assert [job["replica"] for job in actions["jobs"]] == [1, 2, 3]
    for job in actions["jobs"]:
        replica = job["replica"]
        job_id, runner_id = expected_jobs[replica]
        assert job["id"] == job_id
        assert job["runner_id"] == runner_id
        assert job["runner_name"] == f"GitHub Actions {runner_id}"
        assert job["name"] == f"Exact D0 source v2 pretag replica {replica}"
        assert job["head_sha"] == V2_COMMIT
        assert job["run_attempt"] == 1
        assert job["status"] == "completed" and job["conclusion"] == "failure"

    expected_artifacts = {
        1: (
            8_737_577_498,
            "sha256:471e605c17ddf21f540304d1339c4375491a1aac2481caaf9284b039ee242997",
            "21ada108d9eeaf0f750e97ab3643fcb1a96b2f4476b7be2d954594e88159bfb1",
            "4df121b6cb9d369cdb22c175be31e9faff5d0b864f0113870c2f62c20e73013c",
            "77c7f0143534829dd764cbe9185ef6e53b484407010302d767cfbe858d29285a",
        ),
        2: (
            8_737_573_441,
            "sha256:3bff125ba9b41342331ba7af48dc6022c740d46820b2c2b2a4f422a35255a324",
            "79460fa08d4f0461438133dd698fdbaef5e67702c6ebba4b8b54817942183aa2",
            "20373a92d2589500ede0ab88d3eda779d27c3c8a06110d193e38a8c5f7d3cf22",
            "49cce162d39fde196d27ae7bcd3dbbf2db46f0f8ea60fe16eaa91135b861f1cb",
        ),
        3: (
            8_737_576_101,
            "sha256:51957286bec6c2ef1adb40c689140a587ae5b5239a6b49710959cafa1df0a123",
            "e316b62cce467384a3be7115f024c9aec6cdceb54f753d2c16b1c4436997d188",
            "f30a004baaf06715122b4030469ee7f62320ca0dae41c359021cc74d33826f53",
            "7edb110637875dde8cc28a0d6285e967e98778d3f0b7cf7ca3c8cc212ba38b3a",
        ),
    }
    empty_sha = hashlib.sha256(b"").hexdigest()
    assert [item["replica"] for item in actions["artifacts"]] == [1, 2, 3]
    for artifact in actions["artifacts"]:
        replica = artifact["replica"]
        artifact_id, digest, host_sha, ledger_sha, receipt_sha = (
            expected_artifacts[replica]
        )
        assert artifact["id"] == artifact_id
        assert artifact["api_digest"] == digest
        assert artifact["size_bytes"] == 5_218
        assert artifact["expired"] is False
        assert artifact["name"] == (
            f"exp016-d0-source-v2-pretag-replica-{replica}-"
            f"{V2_COMMIT}-30485832444-1"
        )
        extracted = {item["role"]: item for item in artifact["extracted_files"]}
        assert len(extracted) == 8
        assert extracted["host_provenance"]["sha256"] == host_sha
        assert extracted["external_digest_list"]["sha256"] == ledger_sha
        assert extracted["source_gate_receipt"]["sha256"] == receipt_sha
        assert extracted["source_gate_receipt"]["size_bytes"] == 1_998
        assert extracted["installed_packages"]["sha256"] == (
            "6c35549064880b1e05dbc29835fb00940dd9844ac939ffffe2f90c6ca505b583"
        )
        for role in ("junit", "outer_result", "source_gate_stderr", "source_gate_stdout"):
            assert extracted[role]["sha256"] == empty_sha
            assert extracted[role]["size_bytes"] == 0

    expected_receipts = {
        replica: values[-1] for replica, values in expected_artifacts.items()
    }
    for receipt in actions["receipts"]:
        assert receipt["sha256"] == expected_receipts[receipt["replica"]]
        assert receipt["size_bytes"] == 1_998
        assert receipt["commands"] == []
        assert receipt["outcome"] == "source-gate-preflight-failed"
        assert receipt["error"] == {
            "message": "D0 source manifest does not byte-equal the workspace inventory",
            "stage": "manifest",
            "type": "SourceGateError",
        }

    diagnosis = record["diagnosis"]
    causal = diagnosis["observed_causal_failure"]
    reconstruction = causal["independent_git_tree_reconstruction"]
    assert reconstruction == {
        "content_sha256_differences": 0,
        "extra_manifest_paths": 0,
        "git_record_count": 240,
        "manifest_record_count": 240,
        "missing_manifest_paths": 0,
        "mode_differences": [
            {
                "git_mode": "100755",
                "manifest_mode": "100644",
                "path": "tools/exp016_cslc_version_probe_v1",
            }
        ],
        "size_differences": 0,
    }
    masked = diagnosis["masked_static_and_robustness_findings"]
    assert {item["finding_id"] for item in masked} == {
        "origin-url-spelling-mismatch",
        "restrictive-umask-fixture-mode-mismatch",
        "stream-and-archive-total-bound-mismatch",
        "symlinked-venv-path-reconstruction-mismatch",
    }
    assert all(item["causal_for_v2_run"] is False for item in masked)
    assert all(item["observed_in_v2_run"] is False for item in masked)
    assert diagnosis["scientific_system_implicated"] is False
    assert diagnosis["secondary_outer_verifier_failure"]["error_code"] == "E110"

    disposition = record["disposition"]
    assert disposition["failed_run_immutable"] is True
    assert disposition["rerun_for_qualification_forbidden"] is True
    assert disposition["compiler_observation_attempt_remains_unconsumed"] is True
    assert disposition["fresh_branch"] == "agent/private-d0-exp016-source-v3"
    assert disposition["fresh_source_tag"] == "private-d0-exp016-source-v3"
    assert disposition["fresh_qualification_tag"] == "private-d0-exp016-qualified-v3"
    assert record["result"] == {
        "artifacts_created": 3,
        "child_commands_launched": 0,
        "compiler_attempt_consumed": False,
        "compiler_observations": 0,
        "qualifying_source_gate_runs": 0,
        "scientific_result_observed": False,
        "source_gate_preflight_failures": 3,
        "source_tests_executed": 0,
        "status": "closed-failed-hosted-pretag-source-manifest-mode",
    }

    _header, records = _manifest_module().parse_manifest_bytes(MANIFEST.read_bytes())
    records_by_path = {row["path"]: row for row in records}
    for path in (
        V2_CONTRACT,
        V2_FAILURE_RECORD,
        V2_MANIFEST,
        V2_PRETAG_WORKFLOW,
        V2_WORKFLOW,
    ):
        relative = path.relative_to(ROOT).as_posix()
        row = records_by_path[relative]
        assert row["sha256"] == _sha256(path)
        assert row["size_bytes"] == path.stat().st_size
'@ -replace "`r`n", "`n"
$marker = $lf + $lf + "def test_d0_contract_is_canonical_owner_bound_and_exactly_nonpromotable():"
Replace-Exact $marker ($lf + $failureTest + $marker)

$oldParentAssertions = @'
    assert pretag_text.count(V1_COMMIT) == 1
    assert pretag_text.count(V1_TREE) == 1
    assert text.count(V1_COMMIT) == 2
    assert text.count(V1_TREE) == 1
'@ -replace "`r`n", "`n"
$newParentAssertions = @'
    assert pretag_text.count(V2_COMMIT) == 1
    assert pretag_text.count(V2_TREE) == 1
    assert text.count(V2_COMMIT) == 2
    assert text.count(V2_TREE) == 1
    assert text.count(V1_COMMIT) == 1
'@ -replace "`r`n", "`n"
Replace-Exact $oldParentAssertions $newParentAssertions

Replace-Exact `
    '        assert "apptainer exec" not in workflow_text.lower()' `
    (@'
        assert "apptainer exec" not in workflow_text.lower()
        assert (
            workflow_text.count(
                "Normalize the exact credential-free origin representation"
            )
            == 1
        )
        assert workflow_text.count("git remote set-url origin") == 1
'@ -replace "`r`n", "`n")

Replace-Exact `
    '    assert "refs/heads/agent/private-d0-exp016-source-v1" in text' `
    (@'
    assert "refs/heads/agent/private-d0-exp016-source-v1" in text
    assert "/git/ref/heads/agent/private-d0-exp016-source-v2" in text
    assert "refs/heads/agent/private-d0-exp016-source-v2" in text
    assert 'assert_missing_ref(f"tags/{historical_tag}")' in text
    assert "private-d0-exp016-qualified-v2" in text
    assert "refs/tags/private-d0-exp016-source-v2" in pretag_text
    assert "refs/tags/private-d0-exp016-qualified-v2" in pretag_text
'@ -replace "`r`n", "`n")

Replace-Exact `
    '    assert "total_uncompressed <= 64 * 1024 * 1024" in text' `
    (@'
    assert "total_uncompressed <= 64 * 1024 * 1024" in text
    assert "archive_payload = get_bytes(archive_url, 64 * 1024 * 1024)" in text
    assert "info.file_size <= 16 * 1024 * 1024" in text
    runner_text = (ROOT / "tools/run_exp016_d0_source_gate.py").read_text(
        encoding="ascii"
    )
    assert "MAX_COMMAND_STREAM_BYTES: Final = 16 * 1024 * 1024" in runner_text
    assert "MAX_COMBINED_STREAM_BYTES: Final = 16 * 1024 * 1024" in runner_text
'@ -replace "`r`n", "`n")

[IO.File]::WriteAllText($target, $text, [Text.UTF8Encoding]::new($false))
