from __future__ import annotations

import copy
import hashlib
import importlib
from pathlib import Path

import pytest

contract = importlib.import_module("experiments.016_generic_csl_backend.d0r1_contract")
ROOT = Path(__file__).resolve().parents[1]


def _digest(value: object) -> str:
    return hashlib.sha256(contract.canonical_json_bytes(value)).hexdigest()


def _inventory(*, populated: bool = False) -> dict[str, object]:
    files = (
        [
            {
                "mode_octal": "0600",
                "path": "compiler-temp",
                "sha256": hashlib.sha256(b"tmp").hexdigest(),
                "size_bytes": 3,
            }
        ]
        if populated
        else []
    )
    identities = [
        {
            "path": row["path"],
            "sha256": row["sha256"],
            "size_bytes": row["size_bytes"],
        }
        for row in files
    ]
    complete = {
        "directories": [],
        "files": files,
        "root_mode_octal": "0700",
    }
    return {
        "complete_tree_sha256": _digest(complete),
        "directories": [],
        "entry_count": len(files),
        "file_tree_sha256": _digest(identities),
        "files": files,
        "root_mode_octal": "0700",
        "total_bytes": sum(int(row["size_bytes"]) for row in files),
    }


def _directory(
    path: object,
    *,
    mode: str,
    inode: int,
    with_inventory: bool = False,
    populated: bool = False,
) -> dict[str, object]:
    row: dict[str, object] = {
        "ctime_ns": 1,
        "device": 7,
        "gid": 1000,
        "inode": inode,
        "mode_octal": mode,
        "mtime_ns": 1,
        "nlink": 2,
        "path": str(path),
        "resolved_path": str(path),
        "size_bytes": 4096,
        "uid": 1000,
    }
    if with_inventory:
        row["inventory"] = _inventory(populated=populated)
        row["empty"] = not populated
    return row


def _launcher_snapshot(*, populated: bool = False) -> dict[str, object]:
    sdk = contract.SDK_DIRECTORY
    return {
        "sdk_sif_selection": {
            "directory": _directory(sdk, mode="0755", inode=11),
            "glob_pattern": str(sdk / "*.sif"),
            "matches": [str(contract.SDK_SIF_PATH)],
            "selected_path": str(contract.SDK_SIF_PATH),
        },
        "tmpdir": _directory(
            contract.CAMPAIGN_ROOT / "tmp",
            mode="0700",
            inode=12,
            with_inventory=True,
            populated=populated,
        ),
    }


def _network_snapshot(seed: str) -> dict[str, object]:
    paths = {
        "ipv4_route": "/proc/net/route",
        "ipv6_route": "/proc/net/ipv6_route",
        "net_dev": "/proc/net/dev",
        "resolv_conf": "/etc/resolv.conf",
    }
    return {
        name: {
            "path": path,
            "resolved_path": path,
            "sha256": hashlib.sha256(f"{seed}:{name}".encode()).hexdigest(),
            "size_bytes": len(seed) + len(name),
        }
        for name, path in paths.items()
    }


def _exclusivity(*, released: bool = True) -> dict[str, object]:
    return {
        "cleanup_verified": True,
        "lock": {
            "acquired": True,
            "mode_octal": "0600",
            "observation_window": (
                "acquired-before-pre-census-released-after-post-census-"
                "and-monitor-stop-before-receipt"
            ),
            "path": str(contract.SHARED_LOCK_PATH),
            "release_attempted": True,
            "release_completed": released,
            "release_error_type": None if released else "OSError",
            "release_result": "released" if released else "failed",
            "shared_across_campaigns": True,
        },
        "monitor": {
            "anomalies": [],
            "complete": True,
            "interval_milliseconds": 50,
            "sample_count": 1,
            "started_before_processes": True,
            "stopped_after_processes": True,
        },
        "post_census": [],
        "pre_census": [],
        "unexpected_post": [],
        "unexpected_pre": [],
    }


def _outcome(
    *,
    status: str,
    worker: dict[str, object],
    reasons: list[str],
) -> dict[str, object]:
    passing = status == contract.PASS_STATUS
    return {
        "advances_to_f0": passing,
        "compiler_facts_imported": passing,
        "compiler_observation_recorded": passing,
        "importer_invocations": worker["importer_invocations"],
        "importer_record_retained": worker["importer_record_retained"],
        "next_gate": contract.NEXT_GATE,
        "output_eligible_for_f0": passing,
        "reason_codes": reasons,
        "status": status,
        "worker_outcome": worker["worker_outcome"],
    }


def test_exact_fifteen_key_environment_and_tmpdir_binding() -> None:
    literal = contract.expected_environment()
    evidence = {
        "literal": literal,
        "sha256": _digest(literal),
    }
    assert len(literal) == 15
    assert literal["TMPDIR"] == str(contract.CAMPAIGN_ROOT / "tmp")
    assert "IMPORT_PATH" not in literal
    assert "CSL_IMPORT_PATH" not in literal
    assert contract._validate_environment(evidence) == evidence["sha256"]

    for mutation in ("missing", "extra", "changed"):
        bad = copy.deepcopy(evidence)
        if mutation == "missing":
            del bad["literal"]["TMPDIR"]
        elif mutation == "extra":
            bad["literal"]["IMPORT_PATH"] = "/tmp"
        else:
            bad["literal"]["TMPDIR"] = "/tmp"
        bad["sha256"] = _digest(bad["literal"])
        with pytest.raises(contract.D0R1ContractError):
            contract._validate_environment(bad)


def test_external_tcb_exact_fifteen_role_and_g1l_whole_object_binding() -> None:
    rows = contract.expected_external_tcb()
    assert [row["role"] for row in rows] == list(contract.EXTERNAL_TCB_ROLES)
    assert len(rows) == 15
    alias = next(row for row in rows if row["role"] == "singularity_alias")
    assert set(alias) == {
        "link_text",
        "mode_octal",
        "path",
        "resolved_path",
        "role",
        "sha256",
        "size_bytes",
    }
    wrapper = {
        "g1l_external_tcb_sha256": contract.G1L_EXTERNAL_TCB_SHA256,
        "post": copy.deepcopy(rows),
        "post_sha256": _digest(rows),
        "pre": rows,
        "pre_sha256": _digest(rows),
        "unchanged": True,
    }
    assert contract._validate_external_tcb(wrapper)

    bad = copy.deepcopy(wrapper)
    bad["g1l_external_tcb_sha256"] = "0" * 64
    with pytest.raises(contract.D0R1ContractError):
        contract._validate_external_tcb(bad)

    missing_post = copy.deepcopy(wrapper)
    missing_post["post"] = None
    missing_post["post_sha256"] = None
    missing_post["unchanged"] = False
    assert not contract._validate_external_tcb(missing_post)


def test_network_is_observational_and_dynamic_counters_are_permitted() -> None:
    record = {
        "endpoint_environment_aliases": [],
        "endpoint_environment_variables": [],
        "network_activity_attribution": "not-established",
        "network_isolation_enforced": False,
        "network_nonuse_claim": False,
        "post": _network_snapshot("post"),
        "pre": _network_snapshot("pre"),
    }
    assert contract._validate_network(record)
    no_post = {**record, "post": None}
    assert not contract._validate_network(no_post)
    for key, value in (
        ("network_nonuse_claim", True),
        ("network_isolation_enforced", True),
        ("network_activity_attribution", "none"),
    ):
        bad = {**record, key: value}
        with pytest.raises(contract.D0R1ContractError):
            contract._validate_network(bad)


def test_launcher_allows_tmp_contents_but_freezes_structural_custody() -> None:
    pre = _launcher_snapshot()
    post = _launcher_snapshot(populated=True)
    post["tmpdir"]["ctime_ns"] = 9
    post["tmpdir"]["mtime_ns"] = 10
    record = {
        "custody_requirements_satisfied": True,
        "post": post,
        "pre": pre,
    }
    assert contract._validate_launcher_custody(record)

    bad = copy.deepcopy(record)
    bad["post"]["tmpdir"]["inode"] = 99
    bad["custody_requirements_satisfied"] = False
    assert not contract._validate_launcher_custody(bad)


@pytest.mark.parametrize(("field", "value"), (("mode_octal", "0775"), ("uid", 0)))
def test_sdk_directory_preflight_requires_mode_0755_and_uid_1000(
    field: str,
    value: object,
) -> None:
    snapshot = _launcher_snapshot()
    snapshot["sdk_sif_selection"]["directory"][field] = value
    with pytest.raises(contract.D0R1ContractError):
        contract._validate_launcher_custody(
            {
                "custody_requirements_satisfied": True,
                "post": copy.deepcopy(snapshot),
                "pre": snapshot,
            }
        )


def test_lock_release_is_qualified_and_error_type_is_identifier_only() -> None:
    assert contract._validate_exclusivity(_exclusivity())
    failed = _exclusivity(released=False)
    assert not contract._validate_exclusivity(failed)
    failed["lock"]["release_error_type"] = "OSError: secret path"
    with pytest.raises(contract.D0R1ContractError):
        contract._validate_exclusivity(failed)


def test_outcome_reason_and_worker_stage_are_exactly_cross_bound() -> None:
    worker = {
        "importer_invocations": 1,
        "importer_record_retained": False,
        "stage": "importer-failed",
        "worker_outcome": contract.WORKER_SUCCESS_OUTCOME,
    }
    errors = [
        {
            "code": "importer-failed",
            "message": "bounded importer failure",
            "stage": "importer-failed",
        }
    ]
    outcome = _outcome(
        status=contract.COLLECTION_FAILURE_STATUS,
        worker=worker,
        reasons=["importer-failed"],
    )
    assert (
        contract._validate_outcome(outcome, errors=errors, worker=worker)
        == contract.COLLECTION_FAILURE_STATUS
    )
    swapped = copy.deepcopy(errors)
    swapped[0]["stage"] = "importer-record-write-failed"
    with pytest.raises(contract.D0R1ContractError):
        contract._validate_outcome(outcome, errors=swapped, worker=worker)
    duplicated = copy.deepcopy(outcome)
    duplicated["reason_codes"] = ["importer-failed", "importer-failed"]
    with pytest.raises(contract.D0R1ContractError):
        contract._validate_outcome(
            duplicated,
            errors=errors,
            worker=worker,
        )


def test_retained_compiler_failure_has_one_exact_error() -> None:
    worker = {
        "importer_invocations": 1,
        "importer_record_retained": True,
        "stage": "complete-compiler-failure",
        "worker_outcome": contract.WORKER_FAILURE_OUTCOME,
    }
    errors = [
        {
            "code": "compiler-returned-positive-exit",
            "message": "target compiler returned a retained positive exit",
            "stage": "complete-compiler-failure",
        }
    ]
    outcome = _outcome(
        status=contract.RETAINED_FAILURE_STATUS,
        worker=worker,
        reasons=["compiler-returned-positive-exit"],
    )
    assert (
        contract._validate_outcome(outcome, errors=errors, worker=worker)
        == contract.RETAINED_FAILURE_STATUS
    )
    bad = copy.deepcopy(errors)
    bad[0]["message"] += " diagnostic"
    with pytest.raises(contract.D0R1ContractError):
        contract._validate_outcome(outcome, errors=bad, worker=worker)


def test_protocol_has_exact_utf8_owner_and_fail_closed_sentence() -> None:
    payload = (
        ROOT / "experiments/016_generic_csl_backend/"
        "D0R1_COMPILER_OBSERVATION_PROTOCOL_2026-07-30.md"
    ).read_bytes()
    text = payload.decode("utf-8")
    assert "Eyüp Başaran" in text
    assert "EyÃ¼p" not in text
    assert (
        "Missing or unqualified\n"
        "controls, TCB, launcher, network-post, exclusivity, or lock-release "
        "evidence\nfails closed and cannot advance F0."
    ) in text
    assert (
        "exact owner UID 1000 and mode `0755`;\ngroup/other write permission"
    ) in text


def _validate_synthetic_worker_stage(
    monkeypatch: pytest.MonkeyPatch,
    *,
    stage: str,
    trees: list[dict[str, object] | None],
) -> dict[str, object]:
    post_import = stage.startswith("post-import-")
    accepted = trees[0] if post_import else None
    monkeypatch.setattr(
        contract,
        "_raw_receipt_evidence",
        lambda _value: (
            {"canonical": True},
            {"outcome": contract.WORKER_SUCCESS_OUTCOME},
        ),
    )
    monkeypatch.setattr(
        contract,
        "_validate_processes",
        lambda *_args, **_kwargs: ({}, {}),
    )
    monkeypatch.setattr(
        contract,
        "_validate_raw_worker",
        lambda *_args, **_kwargs: contract.WORKER_SUCCESS_OUTCOME,
    )
    monkeypatch.setattr(
        contract,
        "_decode_json_evidence",
        lambda *_args, **_kwargs: ({}, {"synthetic": True}),
    )
    monkeypatch.setattr(
        contract,
        "_validate_observation",
        lambda *_args, **_kwargs: None,
    )
    phases = ["pre-import-1", "pre-import-2"]
    if post_import:
        phases.append("post-import")
    return contract._validate_worker(
        {
            "importer": {} if post_import else None,
            "raw_receipt": {},
            "stage": stage,
            "tree": accepted,
            "tree_observations": [
                {"phase": phase, "tree": tree}
                for phase, tree in zip(phases, trees, strict=True)
            ],
        },
        processes={},
        environment_sha256="a" * 64,
        controls=None,
    )


@pytest.mark.parametrize(
    "trees",
    (
        [None, None],
        [None, _inventory()],
        [_inventory(), None],
    ),
)
def test_pre_import_observation_failure_accepts_one_or_two_null_rows(
    monkeypatch: pytest.MonkeyPatch,
    trees: list[dict[str, object] | None],
) -> None:
    result = _validate_synthetic_worker_stage(
        monkeypatch,
        stage="pre-import-tree-observation-failed",
        trees=trees,
    )
    assert result["importer_invocations"] == 0
    assert result["importer_record_retained"] is False


def test_pre_import_race_requires_two_nonnull_unequal_trees(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = _inventory()
    second = _inventory(populated=True)
    result = _validate_synthetic_worker_stage(
        monkeypatch,
        stage="pre-import-tree-race",
        trees=[first, second],
    )
    assert result["importer_invocations"] == 0
    with pytest.raises(contract.D0R1ContractError):
        _validate_synthetic_worker_stage(
            monkeypatch,
            stage="pre-import-tree-race",
            trees=[first, None],
        )
    with pytest.raises(contract.D0R1ContractError):
        _validate_synthetic_worker_stage(
            monkeypatch,
            stage="pre-import-tree-observation-failed",
            trees=[first, second],
        )


def test_post_import_failure_splits_null_observation_from_nonnull_race(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    accepted = _inventory()
    different = _inventory(populated=True)
    failed = _validate_synthetic_worker_stage(
        monkeypatch,
        stage="post-import-tree-observation-failed",
        trees=[accepted, accepted, None],
    )
    assert failed["importer_invocations"] == 1
    assert failed["importer_record_retained"] is True
    raced = _validate_synthetic_worker_stage(
        monkeypatch,
        stage="post-import-tree-race",
        trees=[accepted, accepted, different],
    )
    assert raced["importer_record_retained"] is True
    with pytest.raises(contract.D0R1ContractError):
        _validate_synthetic_worker_stage(
            monkeypatch,
            stage="post-import-tree-race",
            trees=[accepted, accepted, None],
        )
    with pytest.raises(contract.D0R1ContractError):
        _validate_synthetic_worker_stage(
            monkeypatch,
            stage="post-import-tree-observation-failed",
            trees=[accepted, accepted, different],
        )


def test_protocol_closes_observation_failure_and_pre_census_release() -> None:
    text = (
        ROOT / "experiments/016_generic_csl_backend/"
        "D0R1_COMPILER_OBSERVATION_PROTOCOL_2026-07-30.md"
    ).read_text(encoding="utf-8")
    assert "`pre-import-tree-observation-failed`" in text
    assert "`post-import-tree-observation-failed`" in text
    assert "one or both ordered pre-import\nobservations are null" in text
    assert "requires two non-null unequal trees" in text
    assert "preflight process census failed: <TYPE>" in text
    assert "persists only after release" in " ".join(text.split())
