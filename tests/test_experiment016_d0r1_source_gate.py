"""Adversarial checks for the prospective D0R1 source qualification."""

from __future__ import annotations

import copy
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

import pytest

GATE = importlib.import_module("tools.run_exp016_d0r1_source_gate")
VERIFY = importlib.import_module("tools.verify_exp016_d0r1_source_receipt")
BUILDER = importlib.import_module("tools.build_exp016_d0r1_contract")
MANIFEST = importlib.import_module("tools.build_exp016_g1_source_manifest")
ROOT = Path(__file__).resolve().parents[1]

COMMIT_A = "a" * 40
TREE_A = "1" * 40
COMMIT_B = "b" * 40
TREE_B = "2" * 40
COMPAT_OBJECT = "3" * 40
SOURCE_OBJECT = "c" * 40
HISTORICAL = (
    {
        "commit": "5" * 40,
        "tag": "private-d0-exp016-qualified-v3",
        "tag_object": "4" * 40,
        "tree": "6" * 40,
    },
    {
        "commit": "8" * 40,
        "tag": "private-d0-exp016-source-v3",
        "tag_object": "7" * 40,
        "tree": "9" * 40,
    },
)
SYNTHETIC_NODEIDS = (
    "tests/test_experiment016_d0r1_source_gate.py::test_synthetic_a",
    "tests/test_experiment016_d0r1_source_gate.py::test_synthetic_b",
)


def _path(root: Path, relative: str) -> Path:
    return root / Path(*PurePosixPath(relative).parts)


def _canonical(value: object) -> bytes:
    return GATE._canonical_json_bytes(value) + b"\n"


def _write(path: Path, payload: bytes, *, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    if os.name == "posix":
        path.chmod(0o755 if executable else 0o644)


def _binding(
    path: Path, relative: str, *, executable: bool = False
) -> dict[str, object]:
    payload = path.read_bytes()
    return {
        "mode_octal": "0755" if executable else "0644",
        "path": relative,
        "sha256": GATE._sha256(payload),
        "size_bytes": len(payload),
    }


def _source_tag_payload(workspace: Path) -> bytes:
    contract_raw = _path(workspace, GATE.CONTRACT_PATH).read_bytes()
    contract = json.loads(contract_raw)
    qualification = contract["source_qualification"]
    manifest = qualification["source_manifest"]
    protocol = qualification["protocol"]
    generic = qualification["generic_compatibility_evidence"]
    run_id = "123456"
    fields = {
        "d0r1-source-pretag-status": "qualified",
        "source-tag-commit": COMMIT_B,
        "source-tag-tree": TREE_B,
        "compatibility-tag-object": COMPAT_OBJECT,
        "compatibility-tag-commit": COMMIT_A,
        "compatibility-tag-tree": TREE_A,
        "contract-sha256": GATE._sha256(contract_raw),
        "source-manifest-sha256": manifest["sha256"],
        "protocol-sha256": protocol["sha256"],
        "generic-compat-receipt-sha256": generic["receipt"]["sha256"],
        "generic-compat-sidecar-sha256": generic["receipt_sidecar"]["sha256"],
        "generic-compat-live-verification-sha256": generic["same_host_verification"][
            "sha256"
        ],
        "generic-compat-closure-record-sha256": generic["closure_record"]["sha256"],
        "pretag-run-id": run_id,
        "pretag-run-attempt": "1",
        "designated-replica": "1",
        "pretag-designated-receipt-sha256": "d" * 64,
        "pretag-designated-outer-result-sha256": "e" * 64,
    }
    for replica in (1, 2, 3):
        prefix = f"pretag-artifact-replica-{replica}-"
        fields[prefix + "id"] = str(9000 + replica)
        fields[prefix + "name"] = (
            f"exp016-d0r1-source-v1-pretag-replica-{replica}-{COMMIT_B}-{run_id}-1"
        )
        fields[prefix + "digest"] = f"sha256:{replica}" + "0" * 63
        fields[prefix + "size-bytes"] = str(1000 + replica)
    assert tuple(fields) == GATE.SOURCE_TAG_FIELD_ORDER
    body = "\n".join(
        [
            GATE.SOURCE_TAG_NARRATIVE,
            *(f"{key}: {value}" for key, value in fields.items()),
        ]
    )
    return (
        f"object {COMMIT_B}\n"
        "type commit\n"
        f"tag {GATE.EXPECTED_SOURCE_TAG}\n"
        f"tagger {GATE.TAGGER_IDENTITY} 1785348000 +0300\n\n"
        f"{body}\n"
    ).encode()


def _make_workspace(tmp_path: Path) -> tuple[Path, Path, dict[str, object]]:
    workspace = (tmp_path / "workspace").resolve()
    workspace.mkdir(parents=True)
    (workspace / "src").mkdir()
    required = {
        *GATE.RUFF_FILES,
        *BUILDER.CONTROL_PATHS.values(),
        GATE.PROTOCOL_PATH,
        *GATE.GENERIC_EVIDENCE_PATHS.values(),
        GATE.MANIFEST_TOOL_PATH,
        BUILDER.LICENSE_PATH,
    }
    for relative in sorted(required):
        target = _path(workspace, relative)
        source = ROOT / relative
        payload = (
            source.read_bytes()
            if source.is_file()
            else f"fixture source for {relative}\n".encode("ascii")
        )
        _write(
            target,
            payload,
            executable=relative == BUILDER.CONTROL_PATHS["version_probe"],
        )

    manifest_raw, manifest_header = MANIFEST.build_manifest_bytes(
        workspace,
        contract_path=GATE.CONTRACT_PATH,
        manifest_path=GATE.MANIFEST_PATH,
    )
    _write(_path(workspace, GATE.MANIFEST_PATH), manifest_raw)
    controls = {
        role: _binding(
            _path(workspace, relative),
            relative,
            executable=role == "version_probe",
        )
        for role, relative in sorted(BUILDER.CONTROL_PATHS.items())
    }
    generic = {
        role: _binding(_path(workspace, relative), relative)
        for role, relative in sorted(GATE.GENERIC_EVIDENCE_PATHS.items())
    }
    protocol = _binding(
        _path(workspace, GATE.PROTOCOL_PATH),
        GATE.PROTOCOL_PATH,
    )
    manifest_binding = {
        "entry_count": manifest_header["entry_count"],
        "path": GATE.MANIFEST_PATH,
        "records_sha256": manifest_header["records_sha256"],
        "sha256": GATE._sha256(manifest_raw),
        "size_bytes": len(manifest_raw),
    }
    contract_raw, contract = BUILDER.assemble_contract_bytes(
        git_custody={
            "commit_a": COMMIT_A,
            "compatibility_tag_object": COMPAT_OBJECT,
            "historical_tags": [dict(item) for item in HISTORICAL],
            "tree_a": TREE_A,
        },
        manifest_binding=manifest_binding,
        protocol_binding=protocol,
        generic_bindings=generic,
        control_bindings=controls,
        license_binding=_binding(
            _path(workspace, BUILDER.LICENSE_PATH),
            BUILDER.LICENSE_PATH,
        ),
    )
    contract_path = _path(workspace, GATE.CONTRACT_PATH)
    _write(contract_path, contract_raw)
    return workspace, contract_path, contract


def _fake_git(
    monkeypatch: pytest.MonkeyPatch,
    *,
    mode: str,
    extra_parent: str | None = None,
) -> list[tuple[str, ...]]:
    calls: list[tuple[str, ...]] = []
    tag_records = {
        GATE.EXPECTED_COMPATIBILITY_TAG: {
            "commit": COMMIT_A,
            "object": COMPAT_OBJECT,
            "tree": TREE_A,
        },
        **{
            str(item["tag"]): {
                "commit": item["commit"],
                "object": item["tag_object"],
                "tree": item["tree"],
            }
            for item in HISTORICAL
        },
    }
    parent_line = f"{COMMIT_B} {COMMIT_A}"
    if extra_parent is not None:
        parent_line += f" {extra_parent}"

    def call(
        _workspace: Path,
        arguments: tuple[str, ...],
        *,
        accepted_returncodes: frozenset[int] = frozenset({0}),
    ) -> tuple[int, str]:
        calls.append(arguments)
        fixed = {
            ("rev-parse", "--verify", "HEAD"): COMMIT_B + "\n",
            ("rev-parse", "HEAD^{tree}"): TREE_B + "\n",
            ("rev-list", "--parents", "-n", "1", "HEAD"): parent_line + "\n",
            ("rev-parse", f"{COMMIT_A}^{{tree}}"): TREE_A + "\n",
            ("status", "--porcelain=v1", "--untracked-files=all"): "",
            ("remote", "get-url", "origin"): GATE.EXPECTED_ORIGIN + "\n",
            (
                "diff",
                "--name-status",
                "--no-renames",
                COMMIT_A,
                "HEAD",
            ): "".join(f"A\t{item}\n" for item in GATE.EXACT_A_TO_B_ADD_ONLY_ALLOWLIST),
            ("tag", "--points-at", "HEAD"): (
                "" if mode == "pretag" else GATE.EXPECTED_SOURCE_TAG + "\n"
            ),
            (
                "cat-file",
                "-t",
                f"refs/tags/{GATE.EXPECTED_SOURCE_TAG}",
            ): "tag\n",
            (
                "rev-parse",
                f"refs/tags/{GATE.EXPECTED_SOURCE_TAG}",
            ): SOURCE_OBJECT + "\n",
            (
                "rev-parse",
                f"{GATE.EXPECTED_SOURCE_TAG}^{{commit}}",
            ): COMMIT_B + "\n",
            (
                "rev-parse",
                f"{GATE.EXPECTED_SOURCE_TAG}^{{tree}}",
            ): TREE_B + "\n",
        }
        if arguments[:3] == ("show-ref", "--verify", "--quiet"):
            ref = arguments[3]
            exists = mode == "tag" and ref.endswith(GATE.EXPECTED_SOURCE_TAG)
            assert not ref.endswith(GATE.EXPECTED_QUALIFICATION_TAG) or not exists
            code = 0 if exists else 1
            assert code in accepted_returncodes
            return code, ""
        for tag, record in tag_records.items():
            values = {
                ("cat-file", "-t", f"refs/tags/{tag}"): "tag\n",
                ("rev-parse", f"refs/tags/{tag}"): record["object"] + "\n",
                ("rev-parse", f"{tag}^{{commit}}"): record["commit"] + "\n",
                ("rev-parse", f"{tag}^{{tree}}"): record["tree"] + "\n",
            }
            if arguments in values:
                return 0, values[arguments]
        if arguments == ("cat-file", "tag", SOURCE_OBJECT):
            assert mode == "tag"
            return 0, _source_tag_payload(_workspace).decode("utf-8")
        try:
            return 0, fixed[arguments]
        except KeyError as error:
            raise AssertionError(f"unexpected Git query: {arguments}") from error

    monkeypatch.setattr(GATE, "_git_call", call)
    return calls


def _fake_processes(
    monkeypatch: pytest.MonkeyPatch,
    *,
    failing: str | None = None,
) -> list[tuple[str, ...]]:
    calls: list[tuple[str, ...]] = []
    ordered = tuple(sorted(SYNTHETIC_NODEIDS))
    digest = GATE._nodeids_sha256(ordered)
    for module in (GATE, VERIFY):
        monkeypatch.setattr(module, "EXPECTED_PYTEST_NODEID_COUNT", len(ordered))
        monkeypatch.setattr(module, "EXPECTED_PYTEST_NODEIDS_SHA256", digest)
        monkeypatch.setattr(module, "EXPECTED_PYTEST_SKIPPED_NODEIDS", ())

    class FakeProcess:
        def __init__(self, argv, **kwargs) -> None:
            arguments = tuple(argv)
            calls.append(arguments)
            if arguments[3:5] == ("ruff", "check"):
                name = "ruff-check"
            elif arguments[3:5] == ("ruff", "format"):
                name = "ruff-format-check"
            elif arguments[3] == "pytest":
                name = "pytest-collect" if "--collect-only" in arguments else "pytest"
            else:
                raise AssertionError(arguments)
            self.pid = 8100 + len(calls)
            self.returncode = 9 if name == failing else 0
            if name == "pytest-collect":
                collection = (
                    "\n".join(
                        (
                            *SYNTHETIC_NODEIDS,
                            "",
                            "2/3 tests collected (1 deselected) in 0.01s",
                        )
                    )
                    + "\n"
                ).encode("utf-8")
                kwargs["stdout"].write(collection)
            else:
                kwargs["stdout"].write(f"{name} passed\n".encode("ascii"))
            kwargs["stderr"].write(b"")
            if name == "pytest":
                junit = next(
                    item.split("=", 1)[1]
                    for item in arguments
                    if item.startswith("--junitxml=")
                )
                Path(junit).write_bytes(
                    b'<testsuite name="exp016-d0r1-source-v1" tests="2" '
                    b'failures="0" errors="0" skipped="0">'
                    b'<testcase classname="tests.test_experiment016_d0r1_source_gate" '
                    b'name="test_synthetic_a"/>'
                    b'<testcase classname="tests.test_experiment016_d0r1_source_gate" '
                    b'name="test_synthetic_b"/>'
                    b"</testsuite>"
                )

        def communicate(self, timeout=None):
            return (None, None)

        def kill(self) -> None:
            self.returncode = -9

    monkeypatch.setattr(GATE.subprocess, "Popen", FakeProcess)
    return calls


def _run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    mode: str = "pretag",
) -> tuple[dict[str, object], Path, Path, list[tuple[str, ...]]]:
    workspace, contract_path, _ = _make_workspace(tmp_path)
    _fake_git(monkeypatch, mode=mode)
    children = _fake_processes(monkeypatch)
    receipt = (tmp_path / "evidence" / "d0r1.receipt.json").resolve()
    result = GATE.run_gate(
        workspace=workspace,
        contract=contract_path,
        receipt=receipt,
        mode=mode,
        _skip_platform_check=True,
        _skip_residency_check=True,
    )
    return result, receipt, workspace, children


def test_ruff_check_argv_repeats_exact_per_file_ignores() -> None:
    extension_arguments = tuple(
        argument
        for path, codes in GATE.RUFF_EXTEND_PER_FILE_IGNORES
        for argument in (
            "--extend-per-file-ignores",
            ",".join(f"{path}:{code}" for code in codes),
        )
    )
    assert extension_arguments.count("--extend-per-file-ignores") == len(
        GATE.RUFF_EXTEND_PER_FILE_IGNORES
    )
    assert GATE._ruff_argv("check") == (
        sys.executable,
        "-B",
        "-m",
        "ruff",
        "check",
        "--no-cache",
        *extension_arguments,
        *GATE.RUFF_FILES,
    )
    assert GATE._ruff_argv("format") == (
        sys.executable,
        "-B",
        "-m",
        "ruff",
        "format",
        "--check",
        "--no-cache",
        *GATE.RUFF_FILES,
    )
    assert "--extend-per-file-ignores" not in GATE._ruff_argv("format")


def test_gate_pass_is_canonical_exclusive_source_only_and_anti_cycle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, receipt, _workspace, children = _run(tmp_path, monkeypatch)
    raw = receipt.read_bytes()
    assert raw == _canonical(json.loads(raw))
    assert result == json.loads(raw)
    assert result["schema"] == GATE.RECEIPT_SCHEMA
    assert result["status"] == "pass"
    assert result["outcome"] == "d0r1-source-qualified"
    assert result["authority"] == GATE.SOURCE_ONLY_AUTHORITY
    assert set(result["authority"].values()) == {False}
    assert result["repository"]["git_pre"] == result["repository"]["git_post"]
    git = result["repository"]["git_pre"]
    assert git["commit_a"] == COMMIT_A
    assert git["commit_b"] == COMMIT_B
    assert git["tree_a"] == TREE_A
    assert git["tree_b"] == TREE_B
    assert git["a_to_b_add_only_allowlist"] == list(
        GATE.EXACT_A_TO_B_ADD_ONLY_ALLOWLIST
    )
    contract = json.loads(Path(result["contract"]["path"]).read_bytes())
    repository = contract["source_qualification"]["repository"]
    assert "commit_b" not in repository
    assert "tree_b" not in repository
    assert repository["commit_b_policy"]["literal_self_reference_forbidden"] is True
    assert [item[3] for item in children] == ["ruff", "ruff", "pytest", "pytest"]
    assert children[0] == GATE._ruff_argv("check")
    assert children[1] == GATE._ruff_argv("format")
    collect_argv = children[2]
    pytest_argv = children[3]
    assert "--collect-only" in collect_argv
    assert "--collect-only" not in pytest_argv
    for argv in (collect_argv, pytest_argv):
        assert argv[-len(GATE.D0R1_TEST_FILES) :] == GATE.D0R1_TEST_FILES
        mark_indices = [index for index, token in enumerate(argv) if token == "-m"]
        assert argv[mark_indices[-1] + 1] == GATE.PYTEST_MARK_EXPRESSION
        assert f"markers={GATE.PYTEST_MARKER_REGISTRATION}" in argv
    assert not any(item.startswith("--junitxml=") for item in collect_argv)
    assert any(item.startswith("--junitxml=") for item in pytest_argv)
    assert result["junit"]["nodeids"] == sorted(SYNTHETIC_NODEIDS)
    assert result["junit"]["nodeid_count"] == len(SYNTHETIC_NODEIDS)
    assert result["junit"]["collection_nodeids_equal"] is True
    assert result["junit"]["skipped_nodeids"] == []
    child_tokens = {token.casefold() for argv in children for token in argv}
    assert child_tokens.isdisjoint(
        {"cslc", "cs_python", "csrun", "fabric_simulator", "apptainer"}
    )
    with pytest.raises(GATE.SourceGateError, match="already exists"):
        GATE.run_gate(
            workspace=result["workspace"],
            contract=result["contract"]["path"],
            receipt=receipt,
            mode="pretag",
            _skip_platform_check=True,
            _skip_residency_check=True,
        )


@pytest.mark.parametrize(
    "mutation",
    (
        "allowlist-extra",
        "generic-role-missing",
        "compat-not-a",
        "custody-missing",
        "observation-policy",
        "control-role-extra",
        "historical-extra",
        "g1l-control-drift",
        "source-tag-policy",
    ),
)
def test_contract_policy_mutations_fail_before_children(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    workspace, contract_path, contract = _make_workspace(tmp_path)
    changed = copy.deepcopy(contract)
    repository = changed["source_qualification"]["repository"]
    if mutation == "allowlist-extra":
        repository["a_to_b_add_only_allowlist"].append("target-change.csl")
    elif mutation == "generic-role-missing":
        del changed["source_qualification"]["generic_compatibility_evidence"][
            "same_host_verification"
        ]
    elif mutation == "compat-not-a":
        repository["commit_a"] = COMMIT_B
    elif mutation == "custody-missing":
        del changed["custody"]
    elif mutation == "observation-policy":
        changed["observation_policy"]["invocation_limits"]["runtime_launches"] = 1
    elif mutation == "control-role-extra":
        changed["source_qualification"]["control_bindings"]["extra"] = {
            "mode_octal": "0644",
            "path": "extra",
            "sha256": "0" * 64,
            "size_bytes": 1,
        }
    elif mutation == "historical-extra":
        extra = {
            "commit": "a" * 40,
            "tag": "private-d0-exp016-extra-v3",
            "tag_object": "b" * 40,
            "tree": "c" * 40,
        }
        changed["custody"]["historical_tags"].append(extra)
        repository["historical_tags"] = changed["custody"]["historical_tags"]
    elif mutation == "g1l-control-drift":
        changed["source_qualification"]["control_bindings"]["g1l_collector"][
            "sha256"
        ] = "0" * 64
    else:
        changed["custody"]["source_tag_policy"]["narrative"] = "changed"
    _write(contract_path, _canonical(changed))
    _fake_git(monkeypatch, mode="pretag")
    children = _fake_processes(monkeypatch)
    receipt = (tmp_path / "evidence" / "rejected.receipt.json").resolve()
    result = GATE.run_gate(
        workspace=workspace,
        contract=contract_path,
        receipt=receipt,
        mode="pretag",
        _skip_platform_check=True,
        _skip_residency_check=True,
    )
    assert result["status"] == "fail"
    assert result["outcome"] == "source-gate-preflight-failed"
    assert children == []
    assert receipt.is_file()


def test_gate_and_verifier_independently_parse_exact_source_tag(
    tmp_path: Path,
) -> None:
    workspace, _contract_path, contract = _make_workspace(tmp_path)
    raw = _source_tag_payload(workspace)
    contract_sha256 = GATE._sha256(_path(workspace, GATE.CONTRACT_PATH).read_bytes())
    gate_fields = GATE._parse_source_tag_payload(
        raw,
        commit_b=COMMIT_B,
        tree_b=TREE_B,
        contract_sha256=contract_sha256,
        contract=contract,
    )
    verifier_fields = VERIFY._parse_source_tag_payload(
        raw,
        commit_b=COMMIT_B,
        tree_b=TREE_B,
        contract_sha256=contract_sha256,
        contract=contract,
    )
    assert tuple(gate_fields) == GATE.SOURCE_TAG_FIELD_ORDER
    assert gate_fields == verifier_fields


@pytest.mark.parametrize("mutation", ("tagger", "narrative", "field-order"))
def test_gate_and_verifier_reject_mutated_source_tag(
    tmp_path: Path,
    mutation: str,
) -> None:
    workspace, _contract_path, contract = _make_workspace(tmp_path)
    raw = _source_tag_payload(workspace)
    if mutation == "tagger":
        raw = raw.replace(GATE.TAGGER_IDENTITY.encode("utf-8"), b"Other <x@y.z>", 1)
    elif mutation == "narrative":
        raw = raw.replace(GATE.SOURCE_TAG_NARRATIVE.encode("ascii"), b"changed", 1)
    else:
        first = b"d0r1-source-pretag-status: qualified\n"
        second = f"source-tag-commit: {COMMIT_B}\n".encode("ascii")
        raw = raw.replace(first + second, second + first, 1)
    contract_sha256 = GATE._sha256(_path(workspace, GATE.CONTRACT_PATH).read_bytes())
    arguments = {
        "commit_b": COMMIT_B,
        "tree_b": TREE_B,
        "contract_sha256": contract_sha256,
        "contract": contract,
    }
    with pytest.raises(GATE.SourceGateError):
        GATE._parse_source_tag_payload(raw, **arguments)
    with pytest.raises(VERIFY.VerificationError):
        VERIFY._parse_source_tag_payload(raw, **arguments)


def test_tag_mode_requires_source_tag_and_qualification_absence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, _receipt, _workspace, _children = _run(
        tmp_path,
        monkeypatch,
        mode="tag",
    )
    assert result["status"] == "pass"
    git = result["repository"]["git_pre"]
    assert git["exact_tags_at_b"] == [GATE.EXPECTED_SOURCE_TAG]
    assert git["source_tag_object"] == SOURCE_OBJECT
    assert tuple(git["source_tag_fields"]) == GATE.SOURCE_TAG_FIELD_ORDER
    assert git["source_tag_fields"]["source-tag-commit"] == COMMIT_B
    assert git["source_tag_fields"]["source-tag-tree"] == TREE_B
    assert git["qualification_tag_absent"] is True
    assert git["compatibility_tag"]["commit"] == COMMIT_A


def test_nonzero_child_retains_terminal_failure_and_stops(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace, contract_path, _ = _make_workspace(tmp_path)
    _fake_git(monkeypatch, mode="pretag")
    children = _fake_processes(monkeypatch, failing="ruff-format-check")
    receipt = (tmp_path / "evidence" / "failure.receipt.json").resolve()
    result = GATE.run_gate(
        workspace=workspace,
        contract=contract_path,
        receipt=receipt,
        mode="pretag",
        _skip_platform_check=True,
        _skip_residency_check=True,
    )
    assert result["status"] == "fail"
    assert result["outcome"] == "source-check-failed"
    assert len(children) == 2
    assert result["commands"][-1]["returncode"] == 9
    assert receipt.is_file()
    assert Path(result["stdout"]["path"]).is_file()
    assert Path(result["stderr"]["path"]).is_file()


def test_verifier_contract_policy_and_git_process_guard_are_independent(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _workspace, _contract_path, contract = _make_workspace(tmp_path)
    qualification = VERIFY._validate_contract(copy.deepcopy(contract))
    assert qualification["repository"]["commit_a"] == COMMIT_A
    changed = copy.deepcopy(contract)
    changed["source_qualification"]["repository"]["a_to_b_add_only_allowlist"].append(
        "experiments/016_generic_csl_backend/pe.csl"
    )
    with pytest.raises(VERIFY.VerificationError) as raised:
        VERIFY._validate_contract(changed)
    assert raised.value.code == "E321"

    launched = False

    def forbidden(*_args: object, **_kwargs: object) -> SimpleNamespace:
        nonlocal launched
        launched = True
        return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

    monkeypatch.setattr(subprocess, "run", forbidden)
    with pytest.raises(VERIFY.VerificationError) as raised:
        VERIFY._git_query(tmp_path, ("cslc", "--version"))
    assert raised.value.code == "E340"
    assert launched is False


def test_gate_and_verifier_reject_merge_parent_lines(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace, contract_path, _contract = _make_workspace(tmp_path)
    extra_parent = "d" * 40
    _fake_git(monkeypatch, mode="pretag", extra_parent=extra_parent)
    children = _fake_processes(monkeypatch)
    receipt = (tmp_path / "evidence" / "merge.receipt.json").resolve()
    result = GATE.run_gate(
        workspace=workspace,
        contract=contract_path,
        receipt=receipt,
        mode="pretag",
        _skip_platform_check=True,
        _skip_residency_check=True,
    )
    assert result["status"] == "fail"
    assert result["errors"][0]["stage"] == "git"
    assert "exactly one parent A" in result["errors"][0]["message"]
    assert children == []

    with pytest.raises(VERIFY.VerificationError) as raised:
        VERIFY._validate_one_parent_line(
            f"{COMMIT_B} {COMMIT_A} {extra_parent}",
            head=COMMIT_B,
            commit_a=COMMIT_A,
        )
    assert raised.value.code == "E341"
    assert VERIFY._git_arguments_allowed(("rev-list", "--parents", "-n", "1", "HEAD"))
    assert not VERIFY._git_arguments_allowed(("rev-parse", "HEAD^"))


@pytest.mark.skipif(os.name != "posix", reason="gate receipts are Linux-only")
def test_gate_receipt_offline_verification_is_nonqualifying(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, receipt, _workspace, _children = _run(tmp_path, monkeypatch)
    consumer_checkout = (tmp_path / "different-consumer-checkout").resolve()
    consumer_checkout.mkdir()
    monkeypatch.chdir(consumer_checkout)
    assert Path(result["workspace"]) != consumer_checkout
    verified = VERIFY.verify_source_receipt(receipt=receipt)
    assert verified["status"] == "structurally-verified"
    assert verified["source_qualified"] is False
    assert verified["live_workspace_verified"] is False
    assert verified["authority"] == VERIFY.SOURCE_ONLY_AUTHORITY
