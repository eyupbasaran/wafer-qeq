from __future__ import annotations

import copy
import hashlib
import importlib.util
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools/build_exp016_d0r1_contract.py"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r1_contract_builder",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


def canonical(value: object) -> bytes:
    return BUILDER.canonical_json_bytes(value) + b"\n"


def binding(
    path: str,
    *,
    digest: str = "1" * 64,
    mode: str = "0644",
    size: int = 17,
) -> dict[str, object]:
    return {
        "mode_octal": mode,
        "path": path,
        "sha256": digest,
        "size_bytes": size,
    }


def fixture_inputs() -> dict[str, object]:
    generic = {
        role: binding(path, digest=f"{index:x}" * 64)
        for index, (role, path) in enumerate(
            BUILDER.GENERIC_EVIDENCE_PATHS.items(),
            start=1,
        )
    }
    controls = {}
    for index, (role, path) in enumerate(BUILDER.CONTROL_PATHS.items()):
        controls[role] = binding(
            path,
            digest=(
                BUILDER.VERSION_PROBE_SHA256
                if role == "version_probe"
                else f"{(index % 15) + 1:x}" * 64
            ),
            mode="0755" if role == "version_probe" else "0644",
            size=456 if role == "version_probe" else 100 + index,
        )
    controls.update(copy.deepcopy(BUILDER.QUALIFIED_G1L_CONTROL_IDENTITIES))
    historical = [
        {
            "commit": "d" * 40,
            "tag": BUILDER.HISTORICAL_TAGS[0],
            "tag_object": "e" * 40,
            "tree": "f" * 40,
        },
        {
            "commit": "d" * 40,
            "tag": BUILDER.HISTORICAL_TAGS[1],
            "tag_object": "1" * 40,
            "tree": "f" * 40,
        },
    ]
    return {
        "control_bindings": controls,
        "generic_bindings": generic,
        "git_custody": {
            "commit_a": "a" * 40,
            "compatibility_tag_object": "b" * 40,
            "historical_tags": historical,
            "tree_a": "c" * 40,
        },
        "license_binding": binding(
            BUILDER.LICENSE_PATH,
            digest=BUILDER.LICENSE_SHA256,
        ),
        "manifest_binding": {
            "entry_count": 321,
            "path": BUILDER.MANIFEST_PATH,
            "records_sha256": "2" * 64,
            "sha256": "3" * 64,
            "size_bytes": 45_678,
        },
        "protocol_binding": binding(BUILDER.PROTOCOL_PATH, digest="4" * 64),
    }


def assemble() -> tuple[bytes, dict[str, object]]:
    values = fixture_inputs()
    return BUILDER.assemble_contract_bytes(**values)


def test_contract_is_deterministic_canonical_and_exactly_six_keyed() -> None:
    first_payload, first = assemble()
    second_payload, second = assemble()
    assert first_payload == second_payload
    assert first == second
    assert first_payload == canonical(first)
    assert first_payload.endswith(b"\n")
    assert b"\r" not in first_payload
    first_payload.decode("ascii")
    assert set(first) == {
        "authority",
        "custody",
        "observation_policy",
        "schema",
        "source_qualification",
        "version",
    }
    assert first["schema"] == BUILDER.SCHEMA
    assert first["version"] == 1
    assert first["authority"] == BUILDER.AUTHORITY
    assert [name for name, allowed in first["authority"].items() if allowed] == [
        "compiler_observation"
    ]
    assert set(first["source_qualification"]) == {
        "control_bindings",
        "generic_compatibility_evidence",
        "protocol",
        "repository",
        "source_manifest",
        "state",
    }


def test_contract_freezes_owner_private_apache_custody_and_literal_a() -> None:
    _payload, contract = assemble()
    custody = contract["custody"]
    repository = contract["source_qualification"]["repository"]
    assert custody["owner"] == {
        "email": "ebasaran21@ku.edu.tr",
        "github": "eyupbasaran",
        "name": "Ey\u00fcp Ba\u015faran",
    }
    assert custody["visibility"] == "private"
    assert custody["origin"] == BUILDER.EXPECTED_ORIGIN
    assert custody["repository_root"] == ("/home/ubuntu/wafer-qeq-d0r1-source-v1")
    assert custody["license"]["identifier"] == "Apache-2.0"
    assert custody["license"]["binding"]["sha256"] == BUILDER.LICENSE_SHA256
    assert custody["commit_a"] == "a" * 40
    assert custody["tree_a"] == "c" * 40
    assert custody["compatibility_tag_object"] == "b" * 40
    assert repository["commit_a"] == custody["commit_a"]
    assert repository["tree_a"] == custody["tree_a"]
    assert repository["compatibility_tag_object"] == custody["compatibility_tag_object"]
    assert [row["tag"] for row in custody["historical_tags"]] == list(
        BUILDER.HISTORICAL_TAGS
    )
    assert custody["tagger_identity"] == BUILDER.TAGGER_IDENTITY
    assert custody["source_tag_policy"] == {
        "annotated": True,
        "artifact_name_template": BUILDER.SOURCE_ARTIFACT_NAME_TEMPLATE,
        "binds_realized_b": True,
        "designated_replica": 1,
        "field_order": list(BUILDER.SOURCE_TAG_FIELD_ORDER),
        "narrative": "WaferQEq Experiment016 D0R1 source v1.",
        "replicas": 3,
        "tagger_identity": BUILDER.TAGGER_IDENTITY,
    }
    assert custody["qualification_tag_policy"] == {
        "annotated": True,
        "artifact_name_template": (
            "exp016-d0r1-source-v1-<commit-b>-<tagged-run-id>-1"
        ),
        "binds_realized_b": True,
        "field_order": list(BUILDER.QUALIFICATION_TAG_FIELD_ORDER),
        "narrative": ("WaferQEq Experiment016 D0R1 source v1 tagged qualification."),
        "tagger_identity": BUILDER.TAGGER_IDENTITY,
    }


def test_contract_freezes_exact_noncyclic_a_to_b_closure() -> None:
    payload, contract = assemble()
    expected = sorted(
        [
            BUILDER.CONTRACT_PATH,
            BUILDER.MANIFEST_PATH,
            *BUILDER.GENERIC_EVIDENCE_PATHS.values(),
        ]
    )
    assert len(expected) == 6
    assert contract["custody"]["a_to_b_add_only_allowlist"] == expected
    assert (
        contract["source_qualification"]["repository"]["a_to_b_add_only_allowlist"]
        == expected
    )
    assert contract["custody"]["commit_b_policy"] == {
        "clean_head": True,
        "direct_child_of_commit_a": True,
        "identity_source": "realized-by-pretag-receipts-and-annotated-source-tag",
        "literal_self_reference_forbidden": True,
    }
    assert b'"commit_b":' not in payload
    assert b'"tree_b":' not in payload
    exclusions = {BUILDER.CONTRACT_PATH, BUILDER.MANIFEST_PATH}
    bound_paths = {
        item["path"]
        for item in contract["source_qualification"]["control_bindings"].values()
    }
    bound_paths.add(contract["source_qualification"]["protocol"]["path"])
    bound_paths.update(
        item["path"]
        for item in contract["source_qualification"][
            "generic_compatibility_evidence"
        ].values()
    )
    assert exclusions.isdisjoint(bound_paths)


def test_contract_freezes_one_shot_target_and_zero_launch_policy() -> None:
    _payload, contract = assemble()
    policy = contract["observation_policy"]
    assert policy["state"] == BUILDER.STATE
    assert policy["campaign_root"] == (
        "/home/ubuntu/wafer-qeq-evidence/exp016-d0r1/run-001"
    )
    assert policy["attempt"] == {
        "claim_name": "attempt.claim",
        "claim_payload_ascii": "waferqeq-exp016-d0r1-attempt-v1 run-001\n",
        "claim_sha256": (
            "0907a1a7e5868cd24f458f9fbead6fd1125d18b161ecac41b38e4426af6654a7"
        ),
        "claim_size_bytes": 40,
        "fresh_o_excl_required": True,
        "outcome_selection_permitted": False,
        "rerun_permitted": False,
    }
    assert policy["observation_authorization_count"] == 1
    assert policy["invocation_limits"] == {
        "compiler_invocations_maximum": 1,
        "importer_invocations_maximum": 1,
        "runtime_launches": 0,
        "simulator_launches": 0,
        "version_probe_invocations_maximum": 1,
        "wse_launches": 0,
    }
    assert policy["importer_invocations_by_terminal_stage"] == {
        "complete-compiler-failure": 1,
        "complete-success": 1,
        "importer-failed": 1,
        "importer-record-write-failed": 1,
        "not-started": 0,
        "post-import-tree-observation-failed": 1,
        "post-import-tree-race": 1,
        "pre-import-tree-observation-failed": 0,
        "pre-import-tree-race": 0,
        "worker-exception": 0,
        "worker-receipt-invalid": 0,
    }
    assert policy["environment"] == {
        "endpoint_alias_prefixes_forbidden": [
            "APPTAINERENV_",
            "SINGULARITYENV_",
        ],
        "endpoint_variables_forbidden": ["CMADDR", "CS_IP_ADDR"],
        "literal": BUILDER.ENVIRONMENT_LITERAL,
        "sha256": hashlib.sha256(
            BUILDER.canonical_json_bytes(BUILDER.ENVIRONMENT_LITERAL)
        ).hexdigest(),
    }
    assert len(policy["environment"]["literal"]) == 15
    assert policy["generic_gate"]["required"] is True
    assert policy["generic_gate"]["same_host_checks_required"] is True
    assert policy["generic_gate"]["authorizes_target_compile"] is False
    assert not any(policy["generic_gate"]["authority"].values())
    assert policy["network"] == {
        "activity_attribution_established": False,
        "endpoint_alias_prefixes_forbidden": ["APPTAINERENV_", "SINGULARITYENV_"],
        "endpoint_variables_forbidden": ["CMADDR", "CS_IP_ADDR"],
        "network_isolation_enforced": False,
        "network_nonuse_claimed": False,
        "pre_post_snapshots_retained": True,
    }
    assert all(policy["nonclaims"].values())
    assert policy["compile_argv"] == BUILDER.COMPILE_ARGV


def test_contract_freezes_toolchain_host_g1l_and_external_tcb() -> None:
    _payload, contract = assemble()
    policy = contract["observation_policy"]
    assert policy["host"] == BUILDER.EXPECTED_HOST
    assert policy["toolchain"]["sdk_release"] == "2.10"
    assert policy["toolchain"]["cslc"]["path"] == BUILDER.CSLC_PATH
    assert policy["toolchain"]["sdk_sif"]["path"] == BUILDER.SDK_SIF_PATH
    assert policy["toolchain"]["apptainer"]["path"] == BUILDER.APPTAINER_PATH
    assert policy["toolchain"]["expected_version_stdout"] == (
        "CSL version 2.10 (Cerebras SDK)\n"
    )
    assert policy["g1l"]["required_status"] == "verified-qualified"
    assert policy["g1l"]["live_same_host_verification_required"] is True
    assert policy["external_tcb"] == {
        "g1l_receipt_binding_required": True,
        "source": "qualified-g1l-receipt.external_tcb",
        "stable_before_after_required": True,
    }


def test_control_role_set_is_exact_and_version_probe_is_executable() -> None:
    _payload, contract = assemble()
    controls = contract["source_qualification"]["control_bindings"]
    assert set(controls) == set(BUILDER.CONTROL_PATHS)
    assert controls["contract_builder"]["path"] == (
        "tools/build_exp016_d0r1_contract.py"
    )
    assert controls["compat_closure_record_builder_test"]["path"] == (
        "tests/test_experiment016_d0r1_compat_closure_record_builder.py"
    )
    assert controls["g1l_collector"]["path"] == (
        "tools/run_exp016_g1l_host_qualification.py"
    )
    assert controls["g1l_verifier"]["path"] == (
        "tools/verify_exp016_g1l_host_qualification_receipt.py"
    )
    assert controls["g1l_contract"]["path"] == (
        "experiments/016_generic_csl_backend/g1l_contract.py"
    )
    assert controls["g1l_frozen_contract"]["path"] == (
        "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"
    )
    assert controls["target_runner"]["path"] == (
        "tools/run_exp016_d0r1_compiler_observation.py"
    )
    assert controls["target_verifier"]["path"] == (
        "tools/verify_exp016_d0r1_compiler_observation_receipt.py"
    )
    assert controls["version_probe"] == {
        "mode_octal": "0755",
        "path": "tools/exp016_cslc_version_probe_v1",
        "sha256": BUILDER.VERSION_PROBE_SHA256,
        "size_bytes": 456,
    }
    for role, identity in BUILDER.QUALIFIED_G1L_CONTROL_IDENTITIES.items():
        assert controls[role] == identity


def test_qualified_g1l_identities_match_the_repository_bytes() -> None:
    for identity in BUILDER.QUALIFIED_G1L_CONTROL_IDENTITIES.values():
        payload = (ROOT / identity["path"]).read_bytes()
        assert identity["mode_octal"] == "0644"
        assert len(payload) == identity["size_bytes"]
        assert hashlib.sha256(payload).hexdigest() == identity["sha256"]


@pytest.mark.parametrize(
    ("role", "field"),
    [
        (role, field)
        for role in BUILDER.QUALIFIED_G1L_CONTROL_IDENTITIES
        for field in ("mode_octal", "path", "sha256", "size_bytes")
    ],
)
def test_parser_rejects_every_qualified_g1l_identity_drift(
    role: str,
    field: str,
) -> None:
    _payload, contract = assemble()
    changed = copy.deepcopy(contract)
    binding_value = changed["source_qualification"]["control_bindings"][role]
    replacements = {
        "mode_octal": "0755",
        "path": f"tests/{role}-drift.py",
        "sha256": "0" * 64,
        "size_bytes": binding_value["size_bytes"] + 1,
    }
    binding_value[field] = replacements[field]
    with pytest.raises(BUILDER.ContractBuildError):
        BUILDER.parse_contract_bytes(canonical(changed))


def mutate_contract(
    mutation: str,
) -> bytes:
    _payload, contract = assemble()
    changed = copy.deepcopy(contract)
    if mutation == "authority":
        changed["authority"]["runtime_launch"] = True
    elif mutation == "owner":
        changed["custody"]["owner"]["github"] = "other"
    elif mutation == "tagger_identity":
        changed["custody"]["tagger_identity"] = "Other <other@example.invalid>"
    elif mutation == "source_tag_narrative":
        changed["custody"]["source_tag_policy"]["narrative"] = "changed"
    elif mutation == "qualification_tagger":
        changed["custody"]["qualification_tag_policy"]["tagger_identity"] = "changed"
    elif mutation == "origin":
        changed["source_qualification"]["repository"]["origin"] = (
            "https://example.invalid/repository.git"
        )
    elif mutation == "allowlist":
        changed["custody"]["a_to_b_add_only_allowlist"].append("extra")
    elif mutation == "literal_b":
        changed["observation_policy"]["commit_b"] = "9" * 40
    elif mutation == "manifest":
        changed["source_qualification"]["source_manifest"]["path"] = "wrong"
    elif mutation == "extra_control":
        changed["source_qualification"]["control_bindings"]["extra"] = binding("extra")
    elif mutation == "missing_control":
        del changed["source_qualification"]["control_bindings"]["target_runner"]
    elif mutation == "version_mode":
        changed["source_qualification"]["control_bindings"]["version_probe"][
            "mode_octal"
        ] = "0644"
    elif mutation == "g1l_drift":
        changed["source_qualification"]["control_bindings"]["g1l_collector"][
            "sha256"
        ] = "0" * 64
    elif mutation == "generic_path":
        changed["source_qualification"]["generic_compatibility_evidence"]["receipt"][
            "path"
        ] = "wrong"
    elif mutation == "runtime":
        changed["observation_policy"]["invocation_limits"]["runtime_launches"] = 1
    elif mutation == "environment_extra":
        changed["observation_policy"]["environment"]["literal"]["EXTRA"] = "1"
    elif mutation == "terminal_stage":
        changed["observation_policy"]["importer_invocations_by_terminal_stage"][
            "not-started"
        ] = 1
    elif mutation == "network_claim":
        changed["observation_policy"]["network"]["network_nonuse_claimed"] = True
    elif mutation == "license":
        changed["custody"]["license"]["binding"]["sha256"] = "0" * 64
    elif mutation == "historical":
        changed["custody"]["historical_tags"].reverse()
        changed["source_qualification"]["repository"]["historical_tags"] = changed[
            "custody"
        ]["historical_tags"]
    else:
        raise AssertionError(mutation)
    return canonical(changed)


@pytest.mark.parametrize(
    "mutation",
    [
        "authority",
        "owner",
        "tagger_identity",
        "source_tag_narrative",
        "qualification_tagger",
        "origin",
        "allowlist",
        "literal_b",
        "manifest",
        "extra_control",
        "missing_control",
        "version_mode",
        "g1l_drift",
        "generic_path",
        "runtime",
        "environment_extra",
        "terminal_stage",
        "network_claim",
        "license",
        "historical",
    ],
)
def test_contract_parser_rejects_policy_mutations(mutation: str) -> None:
    with pytest.raises(BUILDER.ContractBuildError):
        BUILDER.parse_contract_bytes(mutate_contract(mutation))


@pytest.mark.parametrize(
    "payload",
    [
        b'{"a":1,"a":2}\n',
        b'{"a":NaN}\n',
        b'{"a":Infinity}\n',
        b'{"a":1.0}\n',
        b"\xef\xbb\xbf{}\n",
        b"{}\r\n",
        b"{} \n",
        b"{}\n\n",
        b"{}",
    ],
)
def test_strict_json_rejects_noncanonical_encodings(payload: bytes) -> None:
    with pytest.raises(BUILDER.ContractBuildError):
        BUILDER.parse_canonical_json(payload, context="adversarial fixture")


def test_post_publish_closure_rejects_generic_evidence_race(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    values = fixture_inputs()
    changed_generic = copy.deepcopy(values["generic_bindings"])
    changed_generic["receipt"]["sha256"] = "f" * 64
    monkeypatch.setattr(
        BUILDER,
        "_validate_generic_evidence",
        lambda *_args, **_kwargs: changed_generic,
    )
    with pytest.raises(BUILDER.ContractBuildError, match="published generic evidence"):
        BUILDER._verify_published_closure(
            workspace=tmp_path,
            git_text=lambda *_arguments: "",
            git_custody=values["git_custody"],
            generic_bindings=values["generic_bindings"],
            protocol_binding=values["protocol_binding"],
            control_bindings=values["control_bindings"],
            license_binding=values["license_binding"],
            manifest_payload=b"manifest\n",
            manifest_binding=values["manifest_binding"],
            contract_payload=b"contract\n",
            contract={},
        )


def test_contract_success_occurs_only_after_post_publish_reconstruction() -> None:
    source = MODULE_PATH.read_text(encoding="ascii")
    publish = source.index("    _atomic_publish_no_replace(contract_output")
    hook = source.index("    if _post_publish_hook is not None:", publish)
    replay = source.index("    _verify_published_closure(", hook)
    returned = source.index("    return {", replay)
    assert publish < hook < replay < returned


def test_direct_publication_cli_and_four_five_six_status_contract(
    tmp_path: Path,
) -> None:
    arguments = BUILDER._parser().parse_args(["--workspace", str(tmp_path)])
    assert arguments.workspace == tmp_path
    assert not hasattr(arguments, "manifest")
    assert not hasattr(arguments, "output")
    source = MODULE_PATH.read_text(encoding="ascii")
    assert 'parser.add_argument("--manifest"' not in source
    assert 'parser.add_argument("--output"' not in source
    assert "source manifest input must remain outside workspace" not in source
    stages = [
        set(BUILDER.GENERIC_EVIDENCE_PATHS.values()),
        set(BUILDER.GENERIC_EVIDENCE_PATHS.values()) | {BUILDER.MANIFEST_PATH},
        set(BUILDER.EXACT_A_TO_B_ADD_ONLY_ALLOWLIST),
    ]
    for index, paths in enumerate(stages, start=4):

        def git_text(*arguments: str, current: set[str] = paths) -> str:
            assert arguments == (
                "status",
                "--porcelain=v1",
                "--untracked-files=all",
            )
            return "".join(f"?? {path}\n" for path in sorted(current))

        BUILDER._require_untracked_paths(
            git_text=git_text,
            paths=paths,
            context=f"{index}-file stage",
        )
    with pytest.raises(BUILDER.ContractBuildError, match="Git status differs"):
        BUILDER._require_untracked_paths(
            git_text=lambda *_arguments: "?? unrelated\n",
            paths=stages[0],
            context="adversarial stage",
        )


def test_version_probe_mode_regression_and_windows_refusal() -> None:
    path = "tools/exp016_cslc_version_probe_v1"
    assert (
        BUILDER.require_filesystem_git_mode(
            relative=path,
            observed_mode="0755",
            git_mode="100755",
            platform_name="posix",
        )
        == "0755"
    )
    with pytest.raises(BUILDER.ContractBuildError, match="mode mismatch"):
        BUILDER.require_filesystem_git_mode(
            relative=path,
            observed_mode="0644",
            git_mode="100755",
            platform_name="posix",
        )
    with pytest.raises(BUILDER.ContractBuildError, match="frozen Linux checkout"):
        BUILDER.require_filesystem_git_mode(
            relative=path,
            observed_mode="0666",
            git_mode="100755",
            platform_name="nt",
        )
    assert (
        BUILDER.require_filesystem_git_mode(
            relative="tools/ordinary.py",
            observed_mode="0666",
            git_mode="100644",
            platform_name="nt",
        )
        == "0644"
    )


def fake_git() -> tuple[object, object]:
    commit = "a" * 40
    tree = "c" * 40
    tags = {
        BUILDER.EXPECTED_COMPATIBILITY_TAG: ("b" * 40, commit, tree),
        BUILDER.HISTORICAL_TAGS[0]: ("e" * 40, "d" * 40, "f" * 40),
        BUILDER.HISTORICAL_TAGS[1]: ("1" * 40, "d" * 40, "f" * 40),
    }

    def git_text(*arguments: str) -> str:
        if arguments == ("rev-parse", "--verify", "HEAD"):
            return commit + "\n"
        if arguments == ("rev-parse", "HEAD^{tree}"):
            return tree + "\n"
        if arguments == ("rev-parse", "--abbrev-ref", "HEAD"):
            return "HEAD\n"
        if arguments == ("remote", "get-url", "origin"):
            return BUILDER.EXPECTED_ORIGIN + "\n"
        if arguments == ("tag", "--points-at", "HEAD"):
            return BUILDER.EXPECTED_COMPATIBILITY_TAG + "\n"
        if arguments == ("status", "--porcelain=v1", "--untracked-files=all"):
            return "".join(
                f"?? {path}\n"
                for path in sorted(BUILDER.GENERIC_EVIDENCE_PATHS.values())
            )
        if len(arguments) == 3 and arguments[:2] == ("cat-file", "-t"):
            return "tag\n"
        if len(arguments) == 2 and arguments[0] == "rev-parse":
            value = arguments[1]
            if value.startswith("refs/tags/"):
                return tags[value.removeprefix("refs/tags/")][0] + "\n"
            if value.endswith("^{commit}"):
                return tags[value.removesuffix("^{commit}")][1] + "\n"
            if value.endswith("^{tree}"):
                return tags[value.removesuffix("^{tree}")][2] + "\n"
        raise AssertionError(arguments)

    return git_text, lambda _ref: False


def test_git_custody_is_literal_a_and_exact_historical_closure(
    tmp_path: Path,
) -> None:
    git_text, ref_exists = fake_git()
    custody = BUILDER.collect_git_custody(
        tmp_path,
        _git_text_override=git_text,
        _ref_exists_override=ref_exists,
    )
    assert custody == fixture_inputs()["git_custody"]


def test_git_custody_rejects_future_tag_and_extra_workspace_change(
    tmp_path: Path,
) -> None:
    git_text, _ref_exists = fake_git()
    with pytest.raises(BUILDER.ContractBuildError, match="future D0R1 tag"):
        BUILDER.collect_git_custody(
            tmp_path,
            _git_text_override=git_text,
            _ref_exists_override=lambda ref: ref.endswith(BUILDER.EXPECTED_SOURCE_TAG),
        )

    def dirty_git(*arguments: str) -> str:
        result = git_text(*arguments)
        if arguments == ("status", "--porcelain=v1", "--untracked-files=all"):
            return result + " M unrelated.py\n"
        return result

    with pytest.raises(BUILDER.ContractBuildError, match="four-file"):
        BUILDER.collect_git_custody(
            tmp_path,
            _git_text_override=dirty_git,
            _ref_exists_override=lambda _ref: False,
        )


def test_atomic_contract_publish_is_no_replace(tmp_path: Path) -> None:
    output = tmp_path / "contract.json"
    payload, _contract = assemble()
    BUILDER._atomic_publish_no_replace(output, payload)
    assert output.read_bytes() == payload
    if os.name == "posix":
        assert output.stat().st_nlink == 1
        assert output.stat().st_mode & 0o777 == 0o644
    with pytest.raises(BUILDER.ContractBuildError, match="already exists"):
        BUILDER._atomic_publish_no_replace(output, b"replacement\n")
    assert output.read_bytes() == payload


def test_builder_and_test_sources_are_canonical_lf() -> None:
    for path in (MODULE_PATH, Path(__file__)):
        payload = path.read_bytes()
        assert payload.endswith(b"\n")
        assert not payload.startswith(b"\xef\xbb\xbf")
        assert b"\r" not in payload
        payload.decode("ascii")
        assert all(line == line.rstrip(b" \t") for line in payload.splitlines())
