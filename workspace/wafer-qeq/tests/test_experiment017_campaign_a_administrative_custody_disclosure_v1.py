from __future__ import annotations

import ast
from collections import Counter
from dataclasses import replace
import hashlib
import importlib.util
import json

from pathlib import Path, PurePosixPath
import shutil
import sys
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[1]
BUILDER_PATH = (
    ROOT
    / "tools"
    / "build_experiment017_campaign_a_administrative_custody_disclosure_v1.py"
)
VERIFIER_PATH = (
    ROOT
    / "tools"
    / "verify_experiment017_campaign_a_administrative_custody_disclosure_v1.py"
)
EXPECTED_CANDIDATE_BYTES = 6012
EXPECTED_CANDIDATE_FILE_SHA256 = (
    "a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e"
)
EXPECTED_CANDIDATE_RECORD_SHA256 = (
    "a2ffb33cecc1bee83629c34164f3753c537bec9c78488dcfd5dd42d57e861c86"
)


def _load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


builder = _load(
    "experiment017_campaign_a_administrative_custody_disclosure_builder_v1",
    BUILDER_PATH,
)
verifier = _load(
    "experiment017_campaign_a_administrative_custody_disclosure_verifier_v1",
    VERIFIER_PATH,
)


@pytest.fixture
def isolated_layout(tmp_path: Path) -> Any:
    root = (tmp_path / "isolated-repository").resolve()
    root.mkdir()
    for authority in builder.SOURCE_AUTHORITIES:
        source = ROOT.joinpath(*authority.relative_path.parts)
        destination = root.joinpath(*authority.relative_path.parts)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    disclosure = root.joinpath(*builder.DISCLOSURE_RELATIVE_PATH.parts)
    disclosure.parent.mkdir(parents=True, exist_ok=True)
    return builder.DisclosureSourceLayout(root=root)


def _source_path(layout: Any, role: str) -> Path:
    authority = next(
        item for item in builder.SOURCE_AUTHORITIES if item.role == role
    )
    return layout.root.joinpath(*authority.relative_path.parts)


def _disclosure_path(layout: Any) -> Path:
    return layout.root.joinpath(*builder.DISCLOSURE_RELATIVE_PATH.parts)


def _candidate(layout: Any) -> bytes:
    return builder.build_disclosure_candidate_bytes(layout)


def _decoded(raw: bytes) -> dict[str, Any]:
    return json.loads(raw.decode("ascii"))


def _rehashed(envelope: dict[str, Any]) -> bytes:
    envelope["record_sha256"] = verifier.sha256_record(envelope["record"])
    return verifier.canonical_json_bytes(envelope) + b"\n"


def _assert_disclosure_rejected(raw: bytes) -> None:
    with pytest.raises(verifier.DisclosureVerificationError):
        verifier.verify_disclosure_bytes(raw)


def test_production_and_isolated_candidates_are_exact_and_byte_stable(
    isolated_layout: Any,
) -> None:
    production_path = ROOT.joinpath(*builder.DISCLOSURE_RELATIVE_PATH.parts)
    assert not production_path.exists()
    production_first = builder.build_disclosure_candidate_bytes()
    production_second = builder.build_disclosure_candidate_bytes()
    isolated_first = _candidate(isolated_layout)
    isolated_second = _candidate(isolated_layout)
    assert production_first == production_second == isolated_first == isolated_second
    assert len(isolated_first) == EXPECTED_CANDIDATE_BYTES
    assert (
        hashlib.sha256(isolated_first).hexdigest()
        == EXPECTED_CANDIDATE_FILE_SHA256
    )
    assert _decoded(isolated_first)["record_sha256"] == (
        EXPECTED_CANDIDATE_RECORD_SHA256
    )
    assert not production_path.exists()


def test_projection_has_exact_pointers_identities_and_safe_nonclaims(
    isolated_layout: Any,
) -> None:
    raw = _candidate(isolated_layout)
    envelope = _decoded(raw)
    assert set(envelope) == {
        "record",
        "record_sha256",
        "record_sha256_scope",
    }
    record = envelope["record"]
    assert set(record) == {
        "claim_boundary",
        "concurrency_and_timing",
        "historical_receipt_identities",
        "lifecycle_linkage",
        "prior_exposure",
        "redaction_manifest",
        "schema",
        "status",
        "version",
    }
    assert record["claim_boundary"] == {
        "causal_evidence": False,
        "derived_disclosure_not_original_receipt": True,
        "external_preregistration": False,
        "matched_future_pair_eligible": False,
        "raw_receipts_private_and_not_publicly_reverified": True,
        "scientific_outcome_result": False,
        "self_hash_establishes_authenticity": False,
        "timing_evidence": False,
    }
    assert record["concurrency_and_timing"] == {
        "administrative_timing_eligible": False,
        "concurrent_workload_observed": True,
        "sentinel_execution_claimed_uncontended": False,
        "wall_time_or_throughput_claim_allowed": False,
    }
    identities = record["historical_receipt_identities"]
    assert [item["role"] for item in identities] == [
        "preflight",
        "start",
        "completion",
    ]
    assert [item["byte_count"] for item in identities] == [4511, 2123, 5762]
    pointers = record["redaction_manifest"]["pointers"]
    assert len(pointers) == 13
    assert pointers == sorted(
        pointers,
        key=lambda item: (item["source_role"], item["pointer"]),
    )
    assert pointers == [dict(item) for item in builder.REDACTION_POINTERS]
    assert {
        item["pointer"]
        for item in pointers
        if item["source_role"] == "start"
    } == {
        "/record/runner_command/0",
        "/record/runner_command/2",
        "/record/runner_command/5",
    }
    assert record["redaction_manifest"][
        "removed_value_hashes_retained"
    ] is False
    exposure = record["prior_exposure"]
    assert exposure["known_prior_sham_enabled_cell_execution_count"] == 9
    assert exposure["known_prior_sham_enabled_unique_ordinal_count"] == 8
    assert exposure["known_prior_sham_enabled_unique_ordinals"] == [
        0,
        1,
        78,
        79,
        146,
        147,
        204,
        205,
    ]
    assert [item["ordinal"] for item in exposure["retained_shards"]] == [
        0,
        1,
        78,
        79,
        146,
        147,
        204,
        205,
    ]
    lowered = raw.lower()
    for forbidden in (
        b"c:\\\\",
        b"appdata",
        b"administrative_host_elapsed_seconds",
        b"lifecycle_start_local_time",
        b"lifecycle_completion_local_time",
        b"python311",
        b"unrelated_pytest_pid",
        b"2026-",
    ):
        assert forbidden not in lowered


def test_standalone_verifier_works_after_private_sources_are_removed(
    isolated_layout: Any,
    tmp_path: Path,
) -> None:
    raw = _candidate(isolated_layout)
    for authority in builder.SOURCE_AUTHORITIES:
        isolated_layout.root.joinpath(*authority.relative_path.parts).unlink()
    public_copy = tmp_path / "sanitized-disclosure.json"
    public_copy.write_bytes(raw)
    bytes_report = verifier.verify_disclosure_bytes(raw)
    file_report = verifier.verify_disclosure(public_copy)
    assert bytes_report == file_report
    report = bytes_report["record"]
    assert report["status"] == "standalone-sanitized-disclosure-verified"
    assert report["disclosure_file_sha256"] == EXPECTED_CANDIDATE_FILE_SHA256
    assert report["disclosure_record_sha256"] == (
        EXPECTED_CANDIDATE_RECORD_SHA256
    )
    assert report["redaction_pointer_count"] == 13
    assert report["checks"] == {
        "canonical_ascii_json_single_lf": True,
        "exact_frozen_projection": True,
        "exact_thirteen_redaction_pointers": True,
        "owner_or_host_path_leakage_absent": True,
        "private_receipts_or_shards_read_by_verifier": False,
    }


def test_production_disclosure_remains_absent() -> None:
    path = ROOT.joinpath(*builder.DISCLOSURE_RELATIVE_PATH.parts)
    assert path == (
        ROOT
        / "experiments"
        / "017_a2_critical_pair_development"
        / "campaign_a_administrative_custody_disclosure_v1.json"
    )
    assert not path.exists()
    assert not path.is_symlink()


def test_builder_reads_exactly_three_receipts_then_final_rereads(
    isolated_layout: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = Path.read_bytes
    observed: list[Path] = []

    def tracked(path: Path) -> bytes:
        observed.append(path)
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", tracked)
    _candidate(isolated_layout)
    expected = {
        _source_path(isolated_layout, "preflight"),
        _source_path(isolated_layout, "start"),
        _source_path(isolated_layout, "completion"),
    }
    assert set(observed) == expected
    assert Counter(observed) == Counter({path: 2 for path in expected})
    assert all("shards" not in path.parts for path in observed)


def test_source_digest_tamper_is_rejected(isolated_layout: Any) -> None:
    path = _source_path(isolated_layout, "preflight")
    tampered = bytearray(path.read_bytes())
    tampered[0] ^= 1
    path.write_bytes(tampered)
    with pytest.raises(builder.DisclosureBuildError, match="digest changed"):
        _candidate(isolated_layout)


def test_source_noncanonical_bytes_are_rejected_even_when_outer_authority_matches(
    isolated_layout: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = _source_path(isolated_layout, "preflight")
    noncanonical = b" " + path.read_bytes()
    path.write_bytes(noncanonical)
    authority = replace(
        builder.SOURCE_AUTHORITIES[0],
        byte_count=len(noncanonical),
        file_sha256=hashlib.sha256(noncanonical).hexdigest(),
    )
    monkeypatch.setattr(
        builder,
        "SOURCE_AUTHORITIES",
        (authority, *builder.SOURCE_AUTHORITIES[1:]),
    )
    with pytest.raises(builder.DisclosureBuildError, match="canonical"):
        _candidate(isolated_layout)


def test_source_symlink_is_rejected_when_supported(
    isolated_layout: Any,
    tmp_path: Path,
) -> None:
    path = _source_path(isolated_layout, "start")
    outside = tmp_path / "outside-start.json"
    shutil.copyfile(path, outside)
    path.unlink()
    try:
        path.symlink_to(outside)
    except OSError as error:
        pytest.skip(f"filesystem symlink creation unavailable: {error}")
    with pytest.raises(builder.DisclosureBuildError, match="regular file"):
        _candidate(isolated_layout)


@pytest.mark.parametrize(
    "field",
    [
        "preflight_relative_path",
        "start_relative_path",
        "completion_relative_path",
        "disclosure_relative_path",
    ],
)
def test_fixed_relative_paths_cannot_be_redirected(
    isolated_layout: Any,
    field: str,
) -> None:
    redirected = replace(
        isolated_layout,
        **{field: PurePosixPath("redirected.json")},
    )
    with pytest.raises(builder.DisclosureBuildError, match="redirects"):
        _candidate(redirected)


def test_final_reread_detects_a_source_race(
    isolated_layout: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = _source_path(isolated_layout, "preflight")
    original = Path.read_bytes
    target_reads = 0

    def racing_read(path: Path) -> bytes:
        nonlocal target_reads
        raw = original(path)
        if path == target:
            target_reads += 1
            if target_reads == 2:
                return raw + b" "
        return raw

    monkeypatch.setattr(Path, "read_bytes", racing_read)
    with pytest.raises(builder.DisclosureBuildError, match="changed during"):
        _candidate(isolated_layout)
    assert target_reads == 2


def test_disclosure_duplicate_key_is_rejected(isolated_layout: Any) -> None:
    raw = _candidate(isolated_layout)
    marker = b'{"record":{"claim_boundary":'
    assert raw.count(marker) == 1
    duplicate = raw.replace(
        marker,
        b'{"record":{"claim_boundary":null,"claim_boundary":',
        1,
    )
    _assert_disclosure_rejected(duplicate)


def test_disclosure_noncanonical_bytes_are_rejected(
    isolated_layout: Any,
) -> None:
    raw = _candidate(isolated_layout)
    _assert_disclosure_rejected(b" " + raw)


def test_disclosure_nan_is_rejected(isolated_layout: Any) -> None:
    raw = _candidate(isolated_layout)
    marker = b'"version":1}'
    assert raw.count(marker) == 1
    _assert_disclosure_rejected(raw.replace(marker, b'"version":NaN}', 1))


def test_disclosure_requires_exactly_one_final_lf(
    isolated_layout: Any,
) -> None:
    raw = _candidate(isolated_layout)
    _assert_disclosure_rejected(raw[:-1])
    _assert_disclosure_rejected(raw + b"\n")


def test_disclosure_extra_envelope_or_record_keys_are_rejected(
    isolated_layout: Any,
) -> None:
    envelope_extra = _decoded(_candidate(isolated_layout))
    envelope_extra["unexpected"] = False
    _assert_disclosure_rejected(
        verifier.canonical_json_bytes(envelope_extra) + b"\n"
    )
    record_extra = _decoded(_candidate(isolated_layout))
    record_extra["record"]["unexpected"] = False
    _assert_disclosure_rejected(_rehashed(record_extra))


def test_disclosure_self_hash_tamper_is_rejected(
    isolated_layout: Any,
) -> None:
    envelope = _decoded(_candidate(isolated_layout))
    envelope["record_sha256"] = "0" * 64
    _assert_disclosure_rejected(
        verifier.canonical_json_bytes(envelope) + b"\n"
    )


def test_disclosure_owner_path_leakage_is_rejected_after_rehash(
    isolated_layout: Any,
) -> None:
    envelope = _decoded(_candidate(isolated_layout))
    envelope["record"]["redaction_manifest"]["pointers"][0][
        "replacement"
    ] = "C:\\Users\\owner\\private"
    _assert_disclosure_rejected(_rehashed(envelope))


@pytest.mark.parametrize("pointer_count", [12, 14])
def test_disclosure_requires_exactly_thirteen_redaction_pointers(
    isolated_layout: Any,
    pointer_count: int,
) -> None:
    envelope = _decoded(_candidate(isolated_layout))
    pointers = envelope["record"]["redaction_manifest"]["pointers"]
    if pointer_count == 12:
        pointers.pop()
    else:
        pointers.append(dict(pointers[-1]))
    assert len(pointers) == pointer_count
    _assert_disclosure_rejected(_rehashed(envelope))


def test_disclosure_tampered_shard_identity_is_rejected(
    isolated_layout: Any,
) -> None:
    envelope = _decoded(_candidate(isolated_layout))
    envelope["record"]["prior_exposure"]["retained_shards"][0][
        "file_sha256"
    ] = "0" * 64
    _assert_disclosure_rejected(_rehashed(envelope))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sequence", 1),
        ("completion_start_record_sha256", "0" * 64),
        ("start_preflight_record_sha256", "f" * 64),
    ],
)
def test_disclosure_tampered_lifecycle_linkage_is_rejected(
    isolated_layout: Any,
    field: str,
    value: object,
) -> None:
    envelope = _decoded(_candidate(isolated_layout))
    envelope["record"]["lifecycle_linkage"][field] = value
    _assert_disclosure_rejected(_rehashed(envelope))


def test_exclusive_retain_succeeds_once_then_never_clobbers(
    isolated_layout: Any,
) -> None:
    output = _disclosure_path(isolated_layout)
    assert not output.exists()
    raw = builder.retain_disclosure_candidate(isolated_layout)
    assert output.read_bytes() == raw == _candidate(isolated_layout)
    assert not list(output.parent.glob(f".{output.name}.*"))
    before = output.read_bytes()
    with pytest.raises(builder.DisclosureBuildError, match="already exists"):
        builder.retain_disclosure_candidate(isolated_layout)
    assert output.read_bytes() == before
    assert not list(output.parent.glob(f".{output.name}.*"))


def test_retain_link_failure_leaves_no_output_or_temporary(
    isolated_layout: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = _disclosure_path(isolated_layout)

    def fail_link(_source: object, _destination: object) -> None:
        raise OSError("injected hard-link failure")

    monkeypatch.setattr(builder.os, "link", fail_link)
    with pytest.raises(OSError, match="injected hard-link failure"):
        builder.retain_disclosure_candidate(isolated_layout)
    assert not output.exists()
    assert not output.is_symlink()
    assert not list(output.parent.glob(f".{output.name}.*"))


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _imports(tree: ast.Module) -> set[str]:
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
    return imported


def _functions_calling_attribute(tree: ast.Module, attribute: str) -> set[str]:
    result: set[str] = set()
    for function in (
        node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ):
        if any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == attribute
            for node in ast.walk(function)
        ):
            result.add(function.name)
    return result


def _called_attributes(tree: ast.Module) -> set[str]:
    return {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
    }


def test_builder_ast_has_only_fixed_lifecycle_inputs_and_no_enumeration() -> None:
    tree = _tree(BUILDER_PATH)
    source = BUILDER_PATH.read_text(encoding="utf-8")
    diagnostic_literals = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value.startswith("diagnostics/")
    }
    assert diagnostic_literals == {
        str(builder.PREFLIGHT_RELATIVE_PATH),
        str(builder.START_RELATIVE_PATH),
        str(builder.COMPLETION_RELATIVE_PATH),
    }
    assert "shards/outcome-" not in source.lower()
    assert "outcome-000" not in source.lower()
    assert not (
        _called_attributes(tree)
        & {"glob", "rglob", "iterdir", "walk", "scandir", "listdir"}
    )
    assert _functions_calling_attribute(tree, "read_bytes") == {
        "_exclusive_publish",
        "_final_reread_sources",
        "_load_source",
    }


def test_verifier_ast_is_standalone_and_has_no_private_source_dependency() -> None:
    tree = _tree(VERIFIER_PATH)
    source = VERIFIER_PATH.read_text(encoding="utf-8")
    lowered = source.lower()
    for forbidden in (
        "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1",
        "invocation-000000-start.json",
        "invocation-000000-completion.json",
        "preflight.json",
        "c:\\users\\",
        "/home/",
    ):
        assert forbidden not in lowered
    assert _functions_calling_attribute(tree, "read_bytes") == {
        "verify_disclosure"
    }
    assert not (
        _called_attributes(tree)
        & {"glob", "rglob", "iterdir", "walk", "scandir", "listdir"}
    )
    assert "ROOT =" not in source
    assert "subprocess" not in source


def test_tools_import_only_standard_nonexecution_modules() -> None:
    allowed_roots = {
        "__future__",
        "argparse",
        "collections",
        "dataclasses",
        "hashlib",
        "json",
        "os",
        "pathlib",
        "re",
        "sys",
        "tempfile",
        "typing",
    }
    forbidden_roots = {
        "ftplib",
        "http",
        "requests",
        "socket",
        "ssl",
        "subprocess",
        "urllib",
    }
    for path in (BUILDER_PATH, VERIFIER_PATH):
        imported = _imports(_tree(path))
        roots = {name.split(".", 1)[0] for name in imported}
        assert roots <= allowed_roots
        assert not roots & forbidden_roots
        assert not any(
            forbidden in name.lower()
            for name in imported
            for forbidden in (
                "optimizer",
                "runner",
                "solver",
                "waferqeq_compiler",
            )
        )
        source = path.read_text(encoding="utf-8").lower()
        assert "urlopen(" not in source
        assert "requests." not in source
        assert "socket." not in source
        assert "subprocess." not in source


def test_production_path_still_absent_after_all_test_definitions() -> None:
    assert not ROOT.joinpath(*builder.DISCLOSURE_RELATIVE_PATH.parts).exists()
