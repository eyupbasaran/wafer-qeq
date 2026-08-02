from __future__ import annotations

import ast
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Callable

import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments/016_generic_csl_backend"
PACKAGE_SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_observation_tests",
    EXPERIMENT / "__init__.py",
    submodule_search_locations=[str(EXPERIMENT)],
)
assert PACKAGE_SPEC is not None and PACKAGE_SPEC.loader is not None
PACKAGE = importlib.util.module_from_spec(PACKAGE_SPEC)
sys.modules[PACKAGE_SPEC.name] = PACKAGE
PACKAGE_SPEC.loader.exec_module(PACKAGE)
COMPILE = importlib.import_module(f"{PACKAGE_SPEC.name}.compile_development")
OBSERVE = importlib.import_module(f"{PACKAGE_SPEC.name}.observe_compile_v2")
TCB = importlib.import_module(f"{PACKAGE_SPEC.name}.checker_tcb_v1")

FACT_FIXTURE_SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_observation_fact_fixtures",
    REPO / "tests/test_experiment016_compiler_facts_v2.py",
)
assert FACT_FIXTURE_SPEC is not None and FACT_FIXTURE_SPEC.loader is not None
FACT_FIXTURES = importlib.util.module_from_spec(FACT_FIXTURE_SPEC)
sys.modules[FACT_FIXTURE_SPEC.name] = FACT_FIXTURES
FACT_FIXTURE_SPEC.loader.exec_module(FACT_FIXTURES)


def _process_result(
    *,
    stdout: bytes = b"",
    stderr: bytes = b"",
) -> object:
    return COMPILE.BoundedProcessResult(
        started_utc="2026-07-26T12:00:00.000000Z",
        ended_utc="2026-07-26T12:00:00.100000Z",
        duration_ns=100_000_000,
        exit_status=0,
        stdout=stdout,
        stderr=stderr,
        stdout_total_bytes=len(stdout),
        stderr_total_bytes=len(stderr),
        stdout_sha256=hashlib.sha256(stdout).hexdigest(),
        stderr_sha256=hashlib.sha256(stderr).hexdigest(),
        stdout_truncated=False,
        stderr_truncated=False,
        timed_out=False,
        output_limit_exceeded=False,
        capture_complete=True,
        group_termination_attempted=False,
        group_termination_result="not-needed",
    )


class _FakeCompiler:
    def __init__(
        self,
        output_action: Callable[[Path], None],
        *,
        compile_stdout: bytes,
    ) -> None:
        self.output_action = output_action
        self.compile_stdout = compile_stdout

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
            return _process_result(stdout=COMPILE.EXPECTED_CSLC_VERSION_STDOUT)
        assert argv == COMPILE.DOCUMENTED_ARGV
        self.output_action(cwd)
        return _process_result(stdout=self.compile_stdout)


def _partial_output(cwd: Path) -> None:
    output = cwd / "out"
    (output / "empty-directory").mkdir(parents=True)
    (output / "artifact.bin").write_bytes(b"development-only")


def _full_fact_output(cwd: Path) -> None:
    output = cwd / "out"
    (output / "bin").mkdir(parents=True)
    (output / "east/bin").mkdir(parents=True)
    (output / "west/bin").mkdir(parents=True)
    (output / "out.json").write_bytes(
        b'{"params":{"width":"3","height":"1","REDUCE_COLOR_ID":"8"},"colors":{}}'
    )
    (output / "bin/out_rpc.json").write_bytes(FACT_FIXTURES._rpc_payload())
    for px in range(3):
        built = FACT_FIXTURES._build_elf(role="program", px=px)
        (output / f"bin/out_{px}_0.elf").write_bytes(built.payload)
    east = FACT_FIXTURES._build_elf(role="east")
    west = FACT_FIXTURES._build_elf(role="west")
    (output / "east/bin/out_0_0.elf").write_bytes(east.payload)
    (output / "west/bin/out_0_0.elf").write_bytes(west.payload)


def _run(
    tmp_path: Path,
    *,
    name: str,
    output_action: Callable[[Path], None] = _partial_output,
    stdout: bytes = b"unfrozen compiler stdout\n",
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
            compile_stdout=stdout,
        ),
    )
    assert result.outcome == "compile-succeeded-development-only"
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
    path.write_bytes(OBSERVE._canonical_json_bytes(value) + b"\n")


def test_importer_has_only_authority_free_internal_dependency() -> None:
    source = (EXPERIMENT / "observe_compile_v2.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    internal: list[str] = []
    imported_roots: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_roots.extend(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                internal.extend(alias.name for alias in node.names)
            elif node.module is not None:
                imported_roots.append(node.module.split(".", 1)[0])
    assert internal == []
    assert not {
        "subprocess",
        "socket",
        "requests",
        "cerebras",
    }.intersection(imported_roots)
    assert "PRODUCTION_AUTHORIZATION_READY" not in source
    assert "SdkRuntime" not in source
    direct = subprocess.run(
        [
            sys.executable,
            str(EXPERIMENT / "observe_compile_v2.py"),
            "--help",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert direct.returncode == 0
    assert "--run-root" in direct.stdout


def test_tcb_snapshot_is_exact_reproducible_and_non_authorizing() -> None:
    retained = json.loads((EXPERIMENT / "checker_tcb_v1.json").read_bytes())
    generated = TCB.build_manifest()
    assert generated == retained
    assert generated["authority"] == {
        "execution_eligible": False,
        "simulator_launch_authorized": False,
        "timing_eligible": False,
        "wse_launch_authorized": False,
    }
    assert generated["review_state"] == {
        "external_reviewed": False,
        "externally_timestamped": False,
        "frozen": False,
        "state": "development-generated-unfrozen",
    }
    assert generated["dependency_graph"] == {
        "checker_tcb_v1.py": [],
        "compiler_facts_v2.py": [],
        "observe_compile_v2.py": ["compiler_facts_v2.py"],
    }
    assert generated["invocation_profiles"]["compile_observation"] == {
        "argv_template": [
            "python3",
            "experiments/016_generic_csl_backend/observe_compile_v2.py",
            "--run-root",
            "<absolute-run-root>",
            "--output",
            "<absolute-output-path>",
        ],
        "interpreter_identity_authenticated": False,
        "mode": "direct-file",
        "package_init_executed": False,
        "working_directory": "repository-root",
    }
    assert generated["prohibited_import_ledger"]["violations"] == []
    assert generated["totals"]["executable_source_line_count"] > 0


def test_self_consistent_lying_tcb_record_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    retained = json.loads((EXPERIMENT / "checker_tcb_v1.json").read_bytes())
    retained["authority"]["execution_eligible"] = True
    retained["totals"]["size_bytes"] += 1
    core = dict(retained)
    core.pop("manifest_sha256")
    retained["manifest_sha256"] = hashlib.sha256(
        OBSERVE._canonical_json_bytes(core)
    ).hexdigest()
    lying_payload = OBSERVE._canonical_json_bytes(retained) + b"\n"
    assert (
        OBSERVE._strict_json(
            lying_payload,
            context="lying TCB test",
            canonical=True,
        )
        == retained
    )

    real_observe = OBSERVE._observe_regular_file

    def inject_tcb_record(
        path: Path,
        *,
        parent: Path,
        max_bytes: int,
        capture: bool,
        expected_lstat: object | None = None,
    ) -> tuple[dict[str, object], bytes | None]:
        if path.name == "checker_tcb_v1.json":
            assert capture is True
            assert expected_lstat is None
            return (
                {
                    "mode_octal": "0644",
                    "path": "checker_tcb_v1.json",
                    "sha256": hashlib.sha256(lying_payload).hexdigest(),
                    "size_bytes": len(lying_payload),
                },
                lying_payload,
            )
        return real_observe(
            path,
            parent=parent,
            max_bytes=max_bytes,
            capture=capture,
            expected_lstat=expected_lstat,
        )

    monkeypatch.setattr(
        OBSERVE,
        "_observe_regular_file",
        inject_tcb_record,
    )
    with pytest.raises(
        OBSERVE.ObservationSchemaError,
        match="differs from independent reconstruction",
    ):
        OBSERVE._validate_tcb_record()


def test_partial_observation_is_deterministic_complete_and_noneligible(
    tmp_path: Path,
) -> None:
    run_root = _run(tmp_path, name="partial")
    first = OBSERVE.build_observation(run_root)
    second = OBSERVE.build_observation(run_root)
    assert first == second
    assert first["observation_status"] == "partial-development-observation"
    assert set(first["authority"].values()) == {False}
    assert set(first["receipt"]["trust_boundary"].values()) == {False}
    assert first["checker_tcb"]["frozen"] is False
    assert first["checker_tcb"]["external_reviewed"] is False
    assert (
        first["receipt"]["compile_process"]["stdout"]["compiler_origin_authenticated"]
        is False
    )
    assert first["receipt"]["compile_process"]["stdout"]["bytes_base64"]
    tree = first["input_tree"]
    assert tree["complete_tree_sha256"] != tree["file_tree_sha256"]
    directories = {item["path"] for item in tree["directories"]}
    assert "source-package/out/empty-directory" in directories
    assert all("mode_octal" in item for item in tree["files"])
    facts_record = first["compiler_fact_import"]
    assert facts_record["metadata"]["parameters"]["status"] == "absent"
    assert facts_record["programs"] == []
    assert facts_record["route_stdout"]["parsed"] is False
    assert facts_record["resource_report"]["status"] == "unverified"
    assert first["unknown_or_unverified"]
    assert first["namespace_custody"] == {
        "content_treated_as_hostile": True,
        "externally_proven_private_quiescent_read_only": False,
        "path_race_closed_by_importer": False,
        "required_precondition": (
            "an external supervisor must establish private, quiescent, "
            "read-only namespace custody for an authoritative tree identity"
        ),
        "tree_identity_authoritative": False,
    }


def test_real_shape_facts_are_parser_derived_but_still_ineligible(
    tmp_path: Path,
) -> None:
    run_root = _run(
        tmp_path,
        name="full-facts",
        output_action=_full_fact_output,
        stdout=FACT_FIXTURES._route_stdout(),
    )
    record = OBSERVE.build_observation(run_root)
    imported = record["compiler_fact_import"]
    assert imported["metadata"]["parameters"] == {
        "facts": {
            "height": 1,
            "reduce_color_id": 8,
            "width": 3,
        },
        "parsed": True,
    }
    assert imported["metadata"]["rpc"]["parsed"] is True
    assert len(imported["programs"]) == 3
    assert all(item["parsed"] is True for item in imported["programs"])
    assert len(imported["helpers"]) == 2
    assert all(item["parsed"] is True for item in imported["helpers"])
    left = imported["programs"][0]
    assert left["facts"]["logical_coordinate"] == [0, 0]
    assert left["facts"]["structure"]["physical_coordinate"] == [4, 1]
    assert len(left["facts"]["symbolic_task_slots"]) == 7
    assert left["facts"]["queues"]["input_words"][4:6] == [0x48, 0x10]
    structure = left["facts"]["structure"]
    assert structure["local_allocated_section_extent_bytes"] > 0
    assert structure["local_pt_load_reservation_extent_bytes"] > 0
    assert structure["local_conservative_address_space_extent_bytes"] > 0
    assert left["dsr_structural"]["record_count"] is None
    assert left["dsr_structural"]["logical_dsr_ids_authenticated"] is False
    route = imported["route_stdout"]
    assert route["parsed"] is True
    assert route["stdout_contract_frozen"] is False
    assert route["compiler_origin_authenticated"] is False
    assert route["facts"]["declared_row_count"] == 20
    assert route["facts"]["experiment016_contract_observed"] is False
    assert route["facts"]["production_contract_eligible"] is False
    linkage = imported["rpc_to_program_symbol_declarations"]
    assert len(linkage) == 18
    assert {item["declaration_match_count"] for item in linkage} == {1}
    assert all(item["loaded_image_linkage_authenticated"] is False for item in linkage)
    assert set(record["authority"].values()) == {False}


def test_write_cli_record_is_canonical_exclusive_and_outside_tree(
    tmp_path: Path,
) -> None:
    run_root = _run(tmp_path, name="write")
    output = tmp_path / "observation.json"
    digest, record = OBSERVE.write_observation(run_root, output)
    payload = output.read_bytes()
    assert payload == OBSERVE._canonical_json_bytes(record) + b"\n"
    assert hashlib.sha256(payload).hexdigest() == digest
    with pytest.raises(OBSERVE.ObservationPathError, match="fresh"):
        OBSERVE.write_observation(run_root, output)
    with pytest.raises(OBSERVE.ObservationPathError, match="outside"):
        OBSERVE.write_observation(
            run_root,
            run_root / "observation.json",
        )


def test_symlink_in_hostile_tree_is_rejected(tmp_path: Path) -> None:
    run_root = _run(tmp_path, name="symlink")
    target = run_root / "source-package/out/artifact.bin"
    link = run_root / "source-package/out/alias.bin"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(OBSERVE.ObservationPathError, match="unsafe"):
        OBSERVE.build_observation(run_root)


def test_hardlink_in_hostile_tree_is_rejected(tmp_path: Path) -> None:
    run_root = _run(tmp_path, name="hardlink")
    target = run_root / "source-package/out/artifact.bin"
    link = run_root / "source-package/out/alias.bin"
    try:
        os.link(target, link)
    except (OSError, NotImplementedError):
        pytest.skip("hardlink creation is unavailable")
    with pytest.raises(OBSERVE.ObservationPathError, match="unsafe"):
        OBSERVE.build_observation(run_root)


def test_oversized_tree_and_unlisted_output_fail_closed(
    tmp_path: Path,
) -> None:
    oversized_root = _run(tmp_path, name="oversized")
    with pytest.raises(
        OBSERVE.ObservationPathError,
        match="byte-count bound",
    ):
        OBSERVE.build_observation(oversized_root, max_tree_bytes=1)

    unlisted_root = _run(tmp_path, name="unlisted")
    (unlisted_root / "source-package/out/unlisted.bin").write_bytes(b"not in receipt")
    with pytest.raises(
        OBSERVE.ObservationSchemaError,
        match="compiled-output claims contradict",
    ):
        OBSERVE.build_observation(unlisted_root)


def test_malformed_and_duplicate_receipt_json_fail_closed(
    tmp_path: Path,
) -> None:
    malformed = _run(tmp_path, name="malformed")
    (malformed / "development-compile-receipt.json").write_bytes(b'{"receipt_schema":')
    with pytest.raises(
        OBSERVE.ObservationSchemaError,
        match="strict JSON",
    ):
        OBSERVE.build_observation(malformed)

    duplicate = _run(tmp_path, name="duplicate-json")
    (duplicate / "development-compile-receipt.json").write_bytes(b'{"x":1,"x":2}\n')
    with pytest.raises(
        OBSERVE.ObservationSchemaError,
        match="duplicate JSON field",
    ):
        OBSERVE.build_observation(duplicate)


def test_duplicate_source_facts_and_declared_authority_fail_closed(
    tmp_path: Path,
) -> None:
    duplicate = _run(tmp_path, name="duplicate-facts")

    def repeat_source(value: dict[str, object]) -> None:
        source = value["source"]
        assert isinstance(source, dict)
        files = source["files"]
        assert isinstance(files, list)
        files.append(dict(files[0]))

    _rewrite_receipt(duplicate, repeat_source)
    with pytest.raises(
        OBSERVE.ObservationSchemaError,
        match="repeats",
    ):
        OBSERVE.build_observation(duplicate)

    authority = _run(tmp_path, name="declared-authority")

    def authorize(value: dict[str, object]) -> None:
        trust = value["trust"]
        assert isinstance(trust, dict)
        trust["execution_eligible"] = True

    _rewrite_receipt(authority, authorize)
    with pytest.raises(
        OBSERVE.ObservationSchemaError,
        match="nonauthority boundary",
    ):
        OBSERVE.build_observation(authority)


@pytest.mark.parametrize(
    ("mutation", "match"),
    [
        ("host-argv", "version-probe contract differs"),
        ("internal-path", "version-probe contract differs"),
        ("stdout", "exact cslc version bytes differ"),
        ("integrity", "integrity claims are not clean"),
    ],
)
def test_observer_rejects_version_probe_receipt_mutations(
    tmp_path: Path,
    mutation: str,
    match: str,
) -> None:
    run_root = _run(tmp_path, name=f"probe-mutation-{mutation}")

    def mutate(receipt: dict[str, object]) -> None:
        compiler = receipt["compiler"]
        assert isinstance(compiler, dict)
        version_probe = compiler["version_probe"]
        assert isinstance(version_probe, dict)
        if mutation == "host-argv":
            version_probe["host_launcher_argv"] = ["cslc", "--version"]
        elif mutation == "internal-path":
            version_probe["internal_target_path"] = "/cb/wrong/cslc-driver"
        elif mutation == "stdout":
            version_probe["process"] = COMPILE._process_record(
                _process_result(stdout=b"cslc 2.10.0\n")
            )
        else:
            assert mutation == "integrity"
            integrity = receipt["integrity"]
            assert isinstance(integrity, dict)
            integrity["compiler_version_probe_unchanged"] = False

    _rewrite_receipt(run_root, mutate)
    with pytest.raises(OBSERVE.ObservationSchemaError, match=match):
        OBSERVE.build_observation(run_root)


def test_compile_request_cannot_declare_authority(tmp_path: Path) -> None:
    run_root = _run(tmp_path, name="request-authority")
    package_root = run_root / "source-package"
    request_path = package_root / "compile-request.json"
    request = json.loads(request_path.read_bytes())
    request["execution_authorized"] = True
    request_payload = (
        json.dumps(
            request,
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
        )
        + "\n"
    ).encode("ascii")
    request_path.write_bytes(request_payload)

    manifest_path = package_root / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for item in manifest["files"]:
        if item["path"] == "compile-request.json":
            item["sha256"] = hashlib.sha256(request_payload).hexdigest()
    manifest_payload = (
        json.dumps(
            manifest,
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
        )
        + "\n"
    ).encode("ascii")
    manifest_path.write_bytes(manifest_payload)

    snapshot = OBSERVE._inventory_tree(
        run_root,
        max_entries=OBSERVE.DEFAULT_MAX_TREE_ENTRIES,
        max_total_bytes=OBSERVE.DEFAULT_MAX_TREE_BYTES,
    )
    static_records = tuple(
        {
            "path": str(item["path"])[len("source-package/") :],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in snapshot["files"]
        if str(item["path"]).startswith("source-package/")
        and not str(item["path"]).startswith("source-package/out/")
    )
    static_sha = OBSERVE._file_tree_sha256(static_records)
    receipt_source = {
        "device_program_sha256": manifest["device_program_sha256"],
        "image_sha256": manifest["image_sha256"],
        "package_bytes": sum(int(item["size_bytes"]) for item in static_records),
        "package_manifest_sha256": hashlib.sha256(manifest_payload).hexdigest(),
        "package_tree_sha256": static_sha,
    }
    integrity = {
        "package_integrity_error": None,
        "package_tree_sha256_after": static_sha,
        "source_package_unchanged": True,
    }
    with pytest.raises(
        OBSERVE.ObservationSchemaError,
        match="compile request differs or declares execution authority",
    ):
        OBSERVE._source_package_observation(
            run_root,
            snapshot,
            receipt_source,
            integrity,
        )
