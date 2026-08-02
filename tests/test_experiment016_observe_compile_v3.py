from __future__ import annotations

import ast
import hashlib
import importlib
import importlib.util
import json
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments/016_generic_csl_backend"
PACKAGE_SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_observation_v3_tests",
    EXPERIMENT / "__init__.py",
    submodule_search_locations=[str(EXPERIMENT)],
)
assert PACKAGE_SPEC is not None and PACKAGE_SPEC.loader is not None
PACKAGE = importlib.util.module_from_spec(PACKAGE_SPEC)
sys.modules[PACKAGE_SPEC.name] = PACKAGE
PACKAGE_SPEC.loader.exec_module(PACKAGE)
COMPILE = importlib.import_module(f"{PACKAGE_SPEC.name}.compile_development")
V2 = importlib.import_module(f"{PACKAGE_SPEC.name}.observe_compile_v2")
V3 = importlib.import_module(f"{PACKAGE_SPEC.name}.observe_compile_v3")

HISTORICAL_WRAPPER = {
    "path": "experiments/016_generic_csl_backend/compile_development.py",
    "sha256": "b7361ed23662aefc8e7937decb84a6fc5ddad4d8439b00dae4665fc27d3b280b",
    "size_bytes": 57_520,
}
HISTORICAL_ARCHIVE_CLOSURE = (
    "5fc10f771e0b73b549f525344728df0a826fda055805041975f5b3eb5956a919"
)
HISTORICAL_ARCHIVE_STDERR = (
    "ad8fe5d8cdffba40f92f7ab70de4e154d98144eb7729d55d0a82b9b132d45f3c"
)


def _process_result(
    *,
    exit_status: int = 0,
    stdout: bytes = b"",
    stderr: bytes = b"",
    capture_complete: bool = True,
    timed_out: bool = False,
    output_limit_exceeded: bool = False,
    group_termination_attempted: bool = False,
    group_termination_result: str = "not-needed",
) -> object:
    return COMPILE.BoundedProcessResult(
        started_utc="2026-07-30T12:00:00.000000Z",
        ended_utc="2026-07-30T12:00:00.100000Z",
        duration_ns=100_000_000,
        exit_status=exit_status,
        stdout=stdout,
        stderr=stderr,
        stdout_total_bytes=len(stdout),
        stderr_total_bytes=len(stderr),
        stdout_sha256=hashlib.sha256(stdout).hexdigest(),
        stderr_sha256=hashlib.sha256(stderr).hexdigest(),
        stdout_truncated=False,
        stderr_truncated=False,
        timed_out=timed_out,
        output_limit_exceeded=output_limit_exceeded,
        capture_complete=capture_complete,
        group_termination_attempted=group_termination_attempted,
        group_termination_result=group_termination_result,
    )


class _FakeCompiler:
    def __init__(
        self,
        output_action: Callable[[Path], None],
        *,
        compile_result: object,
        version_result: object | None = None,
    ) -> None:
        self.output_action = output_action
        self.compile_result = compile_result
        self.version_result = version_result or _process_result(
            stdout=COMPILE.EXPECTED_CSLC_VERSION_STDOUT
        )

    def __call__(
        self,
        argv: tuple[str, ...],
        executable: Path,
        cwd: Path,
        timeout_seconds: int,
        max_output_bytes: int,
        environment: dict[str, str],
    ) -> object:
        del executable, timeout_seconds, max_output_bytes, environment
        if argv == ("cslc-version-probe", "--version"):
            return self.version_result
        assert argv == COMPILE.DOCUMENTED_ARGV
        self.output_action(cwd)
        return self.compile_result


def _minimal_success_output(cwd: Path) -> None:
    output = cwd / "out"
    (output / "empty-directory").mkdir(parents=True)
    (output / "artifact.bin").write_bytes(b"development-only")


def _empty_failure_output(cwd: Path) -> None:
    (cwd / "out/bin").mkdir(parents=True)


def _partial_failure_output(cwd: Path) -> None:
    output = cwd / "out/bin"
    output.mkdir(parents=True)
    (output / "partial.bin").write_bytes(b"partial-untrusted-output")


def _run(
    tmp_path: Path,
    *,
    name: str,
    exit_status: int,
    output_action: Callable[[Path], None],
) -> Path:
    version_probe = tmp_path / f"{name}-cslc-version-probe"
    shutil.copy2(sys.executable, version_probe)
    version_probe.chmod(0o755)
    result = COMPILE.run_development_compile(
        workspace=tmp_path,
        run_name=name,
        cslc_path=Path(sys.executable),
        cslc_version_probe_path=version_probe,
        _process_runner=_FakeCompiler(
            output_action,
            compile_result=_process_result(
                exit_status=exit_status,
                stdout=b"compiler stdout\n",
                stderr=(b"exact compile failure\n" if exit_status else b""),
            ),
        ),
    )
    expected = (
        "compile-succeeded-development-only" if exit_status == 0 else "compile-failed"
    )
    assert result.outcome == expected
    return result.run_root


def _canonical_receipt(run_root: Path) -> tuple[Path, dict[str, object]]:
    path = run_root / "development-compile-receipt.json"
    value = json.loads(path.read_bytes())
    assert isinstance(value, dict)
    return path, value


def _rewrite_receipt(
    run_root: Path,
    mutate: Callable[[dict[str, object]], None],
) -> None:
    path, value = _canonical_receipt(run_root)
    mutate(value)
    path.write_bytes(V3._canonical_json_bytes(value) + b"\n")


def _retarget_to_historical_profile(run_root: Path) -> None:
    receipt_path, receipt = _canonical_receipt(run_root)
    package = run_root / "source-package"
    pe_path = package / "pe.csl"
    pe_payload = pe_path.read_bytes() + b"\n// retained pre-repair source profile\n"
    pe_path.write_bytes(pe_payload)
    pe_sha256 = hashlib.sha256(pe_payload).hexdigest()

    manifest_path = package / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for item in manifest["files"]:
        if item["path"] == "pe.csl":
            item["sha256"] = pe_sha256
            break
    else:  # pragma: no cover - frozen package always contains pe.csl.
        raise AssertionError("package manifest omitted pe.csl")
    manifest_payload = V3._canonical_json_bytes(manifest) + b"\n"
    manifest_path.write_bytes(manifest_payload)

    source = receipt["source"]
    for item in source["files"]:
        if item["path"] == "experiments/016_generic_csl_backend/pe.csl":
            item["sha256"] = pe_sha256
            item["size_bytes"] = len(pe_payload)
            break
    else:  # pragma: no cover - frozen closure always contains pe.csl.
        raise AssertionError("receipt source ledger omitted pe.csl")
    closure_sha256 = hashlib.sha256(
        V3._canonical_json_bytes(source["files"])
    ).hexdigest()
    source["closure_sha256"] = closure_sha256
    receipt["integrity"]["source_closure_sha256_after"] = closure_sha256

    static_records = []
    for path in sorted(package.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(package).as_posix()
        if relative == "out" or relative.startswith("out/"):
            continue
        payload = path.read_bytes()
        static_records.append(
            {
                "path": relative,
                "sha256": hashlib.sha256(payload).hexdigest(),
                "size_bytes": len(payload),
            }
        )
    static_records.sort(key=lambda item: item["path"])
    package_tree_sha256 = hashlib.sha256(
        V3._canonical_json_bytes(static_records)
    ).hexdigest()
    source["package_manifest_sha256"] = hashlib.sha256(manifest_payload).hexdigest()
    source["package_tree_sha256"] = package_tree_sha256
    source["package_bytes"] = sum(item["size_bytes"] for item in static_records)
    receipt["integrity"]["package_tree_sha256_after"] = package_tree_sha256
    receipt["wrapper"] = dict(HISTORICAL_WRAPPER)
    receipt_path.write_bytes(V3._canonical_json_bytes(receipt) + b"\n")


def test_v3_importer_is_pure_and_snapshot_is_outcome_neutral(
    tmp_path: Path,
) -> None:
    source = (EXPERIMENT / "observe_compile_v3.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported_roots: set[str] = set()
    called_attributes: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported_roots.add(node.module.split(".", 1)[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            called_attributes.add(node.func.attr)
    assert not {"subprocess", "socket", "requests", "cerebras"}.intersection(
        imported_roots
    )
    assert not {"open", "write_bytes", "write_text"}.intersection(called_attributes)
    assert "def write_observation" not in source
    assert "def main" not in source

    arbitrary = tmp_path / "outcome-neutral-tree"
    arbitrary.mkdir()
    (arbitrary / "payload.bin").write_bytes(b"ab")
    snapshot = V3.snapshot_tree(arbitrary)
    assert snapshot["files"][0]["path"] == "payload.bin"
    with pytest.raises(V3.ObservationPathError, match="byte-count bound"):
        V3.snapshot_tree(arbitrary, max_tree_bytes=1)


def test_success_delegates_to_v2_but_emits_v3_closed_union(
    tmp_path: Path,
) -> None:
    run_root = _run(
        tmp_path,
        name="success",
        exit_status=0,
        output_action=_minimal_success_output,
    )
    first = V3.build_observation(run_root)
    assert first == V3.build_observation(run_root)
    assert first["observation_schema"] == V3.OBSERVATION_SCHEMA
    assert first["observation_version"] == 3
    assert first["observation_status"] == (
        "accepted-compiler-success-development-observation"
    )
    assert first["compiler_outcome"] == {
        "accepted_outcome": V3.SUCCESS_OUTCOME,
        "closed_union": [V3.SUCCESS_OUTCOME, V3.FAILURE_OUTCOME],
        "compiler_accepted": True,
        "rejected_outcome": None,
        "worker_outcome": V3.SUCCESS_OUTCOME,
    }
    assert "compiler_fact_import" in first
    assert "compile_failure" not in first
    assert set(first["authority"].values()) == {False}
    assert V2.build_observation(run_root)["observation_version"] == 2


def test_exact_failure_is_retained_without_facts_and_v2_rejects(
    tmp_path: Path,
) -> None:
    run_root = _run(
        tmp_path,
        name="failure",
        exit_status=1,
        output_action=_empty_failure_output,
    )
    record = V3.build_observation(run_root)
    assert record == V3.replay_extracted_archive(run_root)
    assert record["observation_status"] == "retained-compiler-failure-observation"
    assert record["compiler_outcome"] == {
        "accepted_outcome": None,
        "closed_union": [V3.SUCCESS_OUTCOME, V3.FAILURE_OUTCOME],
        "compiler_accepted": False,
        "rejected_outcome": V3.FAILURE_OUTCOME,
        "worker_outcome": V3.FAILURE_OUTCOME,
    }
    assert "compiler_fact_import" not in record
    failure = record["compile_failure"]
    assert failure["compiler_fact_import_emitted"] is False
    assert failure["compiler_output_eligible"] is False
    assert failure["reason_interpreted"] is False
    assert failure["stderr_interpreted"] is False
    snapshot = failure["partial_output"]["snapshot"]
    assert snapshot["files"] == []
    assert [item["path"] for item in snapshot["directories"]] == ["bin"]
    assert set(record["authority"].values()) == {False}
    assert set(record["receipt"]["trust_boundary"].values()) == {False}
    assert record["receipt"]["repository_source_authenticated"] is False
    assert record["receipt"]["repository_wrapper_authenticated"] is False
    with pytest.raises(V2.ObservationSchemaError, match="outcome"):
        V2.build_observation(run_root)


def test_failure_accepts_self_bound_historical_source_and_wrapper_profile(
    tmp_path: Path,
) -> None:
    run_root = _run(
        tmp_path,
        name="synthetic-historical-failure",
        exit_status=1,
        output_action=_empty_failure_output,
    )
    current_pe_sha256 = hashlib.sha256((EXPERIMENT / "pe.csl").read_bytes()).hexdigest()
    _retarget_to_historical_profile(run_root)
    record = V3.build_observation(run_root)
    source_claim = record["source_package"]["receipt_source_claim"]
    claimed_pe = next(
        item
        for item in source_claim["files"]
        if item["path"] == "experiments/016_generic_csl_backend/pe.csl"
    )
    assert claimed_pe["sha256"] != current_pe_sha256
    assert record["receipt"]["wrapper_claim"] == {
        **HISTORICAL_WRAPPER,
        "repository_bytes_authenticated": False,
    }
    assert record["source_package"]["repository_source_authenticated"] is False
    assert len(record["source_package"]["packaged_source_bindings"]) == 6
    assert all(
        item["tree_bytes_cross_bound"] is True
        for item in record["source_package"]["packaged_source_bindings"]
    )


def test_optional_exact_extracted_historical_failure_replay() -> None:
    run_root = REPO / ".audit-exp016-d0-v3-b9bd599f" / "run-001/worker/compile"
    if not run_root.is_dir():
        pytest.skip("audit-only extracted historical tree is not present")
    record = V3.replay_extracted_archive(run_root)
    assert record["compiler_outcome"]["rejected_outcome"] == "compile-failed"
    assert (
        record["source_package"]["receipt_source_claim"]["closure_sha256"]
        == HISTORICAL_ARCHIVE_CLOSURE
    )
    assert record["receipt"]["wrapper_claim"] == {
        **HISTORICAL_WRAPPER,
        "repository_bytes_authenticated": False,
    }
    assert (
        record["receipt"]["compile_process"]["stderr"]["sha256"]
        == HISTORICAL_ARCHIVE_STDERR
    )
    assert record["compile_failure"]["partial_output"]["snapshot"]["files"] == []


def test_partial_failed_output_is_bound_but_never_eligible(
    tmp_path: Path,
) -> None:
    run_root = _run(
        tmp_path,
        name="partial-failed-output",
        exit_status=1,
        output_action=_partial_failure_output,
    )
    record = V3.build_observation(run_root)
    output = record["compile_failure"]["partial_output"]
    assert output["exists"] is True
    assert output["compiler_fact_import_emitted"] is False
    assert output["compiler_output_eligible"] is False
    assert [item["path"] for item in output["snapshot"]["files"]] == ["bin/partial.bin"]

    (run_root / "source-package/out/bin/unlisted.bin").write_bytes(b"mutation")
    with pytest.raises(V3.ObservationSchemaError, match="contradict"):
        V3.build_observation(run_root)


@pytest.mark.parametrize(
    "unexpected",
    [
        "compile-timed-out",
        "compile-output-limit-exceeded",
        "compiler-identity-changed",
        "unexpected-future-outcome",
    ],
)
def test_worker_outcome_union_is_closed(
    tmp_path: Path,
    unexpected: str,
) -> None:
    run_root = _run(
        tmp_path,
        name=f"closed-union-{unexpected}",
        exit_status=1,
        output_action=_empty_failure_output,
    )
    _rewrite_receipt(
        run_root, lambda receipt: receipt.__setitem__("outcome", unexpected)
    )
    with pytest.raises(V3.ObservationSchemaError, match="closed union"):
        V3.build_observation(run_root)


@pytest.mark.parametrize(
    "mutation",
    [
        "zero-exit",
        "negative-exit",
        "capture-incomplete",
        "timed-out",
        "output-cap",
        "group-terminated",
        "truncated-stdout",
    ],
)
def test_failed_process_must_be_nonzero_and_fully_captured(
    tmp_path: Path,
    mutation: str,
) -> None:
    run_root = _run(
        tmp_path,
        name=f"failed-process-{mutation}",
        exit_status=1,
        output_action=_empty_failure_output,
    )

    def mutate(receipt: dict[str, object]) -> None:
        process = receipt["invocation"]["process"]
        if mutation == "zero-exit":
            process["exit_status"] = 0
        elif mutation == "negative-exit":
            process["exit_status"] = -9
        elif mutation == "capture-incomplete":
            process["capture_complete"] = False
        elif mutation == "timed-out":
            process["timed_out"] = True
        elif mutation == "output-cap":
            process["output_limit_exceeded"] = True
        elif mutation == "group-terminated":
            process["group_termination_attempted"] = True
            process["group_termination_result"] = "terminated"
        elif mutation == "truncated-stdout":
            process["stdout"]["truncated"] = True
        else:  # pragma: no cover - parametrization is closed above.
            raise AssertionError(mutation)

    _rewrite_receipt(run_root, mutate)
    with pytest.raises(V3.ObservationSchemaError):
        V3.build_observation(run_root)


@pytest.mark.parametrize(
    "mutation",
    ["probe-nonzero", "probe-output", "probe-target", "probe-identity"],
)
def test_failure_requires_exact_clean_version_probe(
    tmp_path: Path,
    mutation: str,
) -> None:
    run_root = _run(
        tmp_path,
        name=f"probe-{mutation}",
        exit_status=1,
        output_action=_empty_failure_output,
    )

    def mutate(receipt: dict[str, object]) -> None:
        probe = receipt["compiler"]["version_probe"]
        if mutation == "probe-nonzero":
            probe["process"] = COMPILE._process_record(
                _process_result(exit_status=1, stderr=b"probe failure")
            )
        elif mutation == "probe-output":
            probe["process"] = COMPILE._process_record(
                _process_result(stdout=b"unexpected version\n")
            )
        elif mutation == "probe-target":
            probe["internal_target_path"] = "/wrong/cslc-driver"
        elif mutation == "probe-identity":
            probe["identity_after_compile"]["inode"] += 1
        else:  # pragma: no cover - parametrization is closed above.
            raise AssertionError(mutation)

    _rewrite_receipt(run_root, mutate)
    with pytest.raises(V3.ObservationSchemaError):
        V3.build_observation(run_root)


def _mutate_control(receipt: dict[str, object], mutation: str) -> None:
    if mutation == "trust":
        receipt["trust"]["execution_authorized"] = True
    elif mutation == "argv":
        receipt["invocation"]["argv"][1] = "./other.csl"
    elif mutation == "integrity":
        receipt["integrity"]["source_package_unchanged"] = False
    elif mutation == "source-closure":
        receipt["source"]["closure_sha256"] = "0" * 64
    elif mutation == "packaged-source":
        for item in receipt["source"]["files"]:
            if item["path"] == "experiments/016_generic_csl_backend/pe.csl":
                item["sha256"] = "0" * 64
                break
        closure = hashlib.sha256(
            V3._canonical_json_bytes(receipt["source"]["files"])
        ).hexdigest()
        receipt["source"]["closure_sha256"] = closure
        receipt["integrity"]["source_closure_sha256_after"] = closure
    elif mutation == "wrapper-path":
        receipt["wrapper"]["path"] = "other-wrapper.py"
    elif mutation == "wrapper-digest":
        receipt["wrapper"]["sha256"] = "not-a-digest"
    elif mutation == "host-shape":
        del receipt["host"]["endpoint_environment"]
    elif mutation == "output-tree":
        receipt["compiled_output"]["tree_sha256"] = "0" * 64
    else:  # pragma: no cover - parametrization is closed below.
        raise AssertionError(mutation)


@pytest.mark.parametrize(
    "mutation",
    [
        "trust",
        "argv",
        "integrity",
        "source-closure",
        "packaged-source",
        "wrapper-path",
        "wrapper-digest",
        "host-shape",
        "output-tree",
    ],
)
def test_failure_control_bindings_fail_closed(
    tmp_path: Path,
    mutation: str,
) -> None:
    run_root = _run(
        tmp_path,
        name=f"control-{mutation}",
        exit_status=1,
        output_action=_empty_failure_output,
    )
    _rewrite_receipt(run_root, lambda receipt: _mutate_control(receipt, mutation))
    with pytest.raises(V3.ObservationSchemaError):
        V3.build_observation(run_root)


def test_failed_compile_may_retain_exactly_absent_output(
    tmp_path: Path,
) -> None:
    run_root = _run(
        tmp_path,
        name="absent-output",
        exit_status=1,
        output_action=lambda cwd: None,
    )
    output = V3.build_observation(run_root)["compile_failure"]["partial_output"]
    assert output == {
        "compiler_fact_import_emitted": False,
        "compiler_output_eligible": False,
        "exists": False,
        "snapshot": None,
    }


def test_failure_receipt_must_be_canonical_and_duplicate_free(
    tmp_path: Path,
) -> None:
    noncanonical = _run(
        tmp_path,
        name="noncanonical-receipt",
        exit_status=1,
        output_action=_empty_failure_output,
    )
    path, receipt = _canonical_receipt(noncanonical)
    path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    with pytest.raises(V3.ObservationSchemaError, match="canonical"):
        V3.build_observation(noncanonical)

    duplicate = _run(
        tmp_path,
        name="duplicate-receipt",
        exit_status=1,
        output_action=_empty_failure_output,
    )
    duplicate_path, _ = _canonical_receipt(duplicate)
    payload = duplicate_path.read_bytes().rstrip(b"\n")
    duplicate_path.write_bytes(b'{"outcome":"compile-failed",' + payload[1:] + b"\n")
    with pytest.raises(V3.ObservationSchemaError, match="duplicate"):
        V3.build_observation(duplicate)
