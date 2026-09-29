from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import re
import sys
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any, ClassVar

ROOT = Path(__file__).resolve().parent
BUILDER_PATH = ROOT / "m4-run002-q4-build-75a03b23-v6.py"
GATE_PATH = (
    ROOT
    / "wafer-qeq-m4"
    / "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"
)
WRAPPER_PATH = (
    ROOT
    / "wafer-qeq-m4"
    / "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh"
)


def _load_builder() -> ModuleType:
    name = "_waferqeq_attempt005_builder_v6_adversarial"
    spec = importlib.util.spec_from_file_location(name, BUILDER_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("could not construct builder import specification")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module


BUILDER = _load_builder()
SOURCE = BUILDER_PATH.read_text(encoding="utf-8", errors="strict")
TREE = ast.parse(SOURCE, filename=str(BUILDER_PATH))


def _typed_equal(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return set(actual) == set(expected) and all(
            _typed_equal(actual[key], value) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _typed_equal(left, right)
            for left, right in zip(actual, expected, strict=True)
        )
    return actual == expected


class _ProbeGate:
    READ_ONLY_CONTAINER_BIND_ROLES: tuple[str, ...] = ()
    EXPECTED_CONTAINER_BIND_LEDGER_FIXED: ClassVar[dict[str, object]] = {
        "schema": "waferqeq.m4-run002-container-bind-qualification-v3",
        "mount_evidence_schema": "waferqeq.m4-run002-q4-mount-evidence-v3",
        "explicit_apptainer_bindpath": {
            "exact_allowlist": True,
            "host_home_root_entry_present": False,
            "value": "a:a:ro,b:b:ro,c:c:ro",
            "sha256": hashlib.sha256(b"a:a:ro,b:b:ro,c:c:ro").hexdigest(),
            "entries": [],
        },
        "host_home_exposed": False,
        "unbound_home_control_visible": False,
    }

    @staticmethod
    def _typed_equal(actual: object, expected: object) -> bool:
        return _typed_equal(actual, expected)


class _HostGate:
    EXPECTED_PREACTIVATION_AUTHORITY: ClassVar[dict[str, object]] = {
        "compile_authorized": False,
        "physical_wse3_authorized": False,
    }
    PREACTIVATION_CLAIM_BOUNDARY = "adversarial harness"
    EXPECTED_CONTAINER_BIND_LEDGER_FIXED: ClassVar[dict[str, object]] = {
        "explicit_apptainer_bindpath": {
            "exact_allowlist": True,
            "host_home_root_entry_present": False,
            "value": "a:a:ro,b:b:ro,c:c:ro",
            "sha256": hashlib.sha256(b"a:a:ro,b:b:ro,c:c:ro").hexdigest(),
            "entries": [],
        }
    }

    def __init__(self, control: dict[str, object]) -> None:
        self.control = control

    @staticmethod
    def _typed_equal(actual: object, expected: object) -> bool:
        return _typed_equal(actual, expected)

    @staticmethod
    def _qualification_timestamp(value: object) -> bool:
        return (
            type(value) is str
            and re.fullmatch(r"2026-08-17T[0-2][0-9]:[0-5][0-9]:[0-5][0-9]Z", value)
            is not None
        )

    def _validate_host_home_control(
        self,
        value: object,
        governance_commit: str,
    ) -> None:
        if governance_commit != BUILDER.GOVERNANCE_COMMIT or not _typed_equal(
            value, self.control
        ):
            raise ValueError("host control differs")


def _snapshot(path: Path, value: dict[str, object]) -> Any:
    data = BUILDER.canonical(value)
    return BUILDER.Snapshot(
        path=path,
        data=data,
        sha256=hashlib.sha256(data).hexdigest(),
        size=len(data),
        mode=0o600,
        device=1,
        inode=2,
        mtime_ns=3,
        ctime_ns=4,
    )


def _home_mount() -> dict[str, object]:
    raw_line = (
        r"124 113 0:98 /private\040root /home/ubuntu rw,nosuid,nodev - "
        "tmpfs - rw,size=65536k,mode=700,uid=1000,gid=1000"
    )
    return {
        "classification": "containall-private-home",
        "path": "/home/ubuntu",
        "mountinfo_exact_target": True,
        "mountinfo": BUILDER.parse_mountinfo_line(raw_line),
    }


class BuilderV6AdversarialTests(unittest.TestCase):
    def test_g7_content_commit_and_attempt005_namespace_are_frozen(self) -> None:
        self.assertEqual(BUILDER.GATE_BYTES, 89748)
        self.assertEqual(BUILDER.WRAPPER_BYTES, 86105)
        self.assertEqual(BUILDER.FOCUSED_TEST_COUNT, 463)
        self.assertEqual(
            BUILDER.GOVERNANCE_COMMIT,
            "75a03b23d26fa5cbd401eac94be3d6c846bbe579",
        )
        self.assertIsNotNone(re.fullmatch(r"[0-9a-f]{40}", BUILDER.GOVERNANCE_COMMIT))
        self.assertNotIn("G7PENDING", SOURCE)
        self.assertIn("g7-75a03b23", str(BUILDER.REPOSITORY_ROOT_PATH))
        self.assertIn("attempt-005", str(BUILDER.REPOSITORY_ROOT_PATH))
        self.assertTrue(str(BUILDER.OUTPUT_RELATIVE).endswith("preactivation_v4.json"))

    def test_frozen_builder_identities_match_the_actual_g7_candidate(self) -> None:
        gate_data = GATE_PATH.read_bytes()
        wrapper_data = WRAPPER_PATH.read_bytes()
        self.assertEqual(
            (len(gate_data), hashlib.sha256(gate_data).hexdigest()),
            (BUILDER.GATE_BYTES, BUILDER.GATE_SHA256),
        )
        self.assertEqual(
            (len(wrapper_data), hashlib.sha256(wrapper_data).hexdigest()),
            (BUILDER.WRAPPER_BYTES, BUILDER.WRAPPER_SHA256),
        )
        name = "_waferqeq_g7_gate_builder_integration"
        spec = importlib.util.spec_from_file_location(name, GATE_PATH)
        if spec is None or spec.loader is None:
            self.fail("could not construct G7 gate import specification")
        gate = importlib.util.module_from_spec(spec)
        sys.modules[name] = gate
        try:
            spec.loader.exec_module(gate)
        finally:
            sys.modules.pop(name, None)
        self.assertEqual(gate.EXPECTED_FOCUSED_TEST_COUNT, BUILDER.FOCUSED_TEST_COUNT)
        source_inputs = next(
            node
            for node in TREE.body
            if isinstance(node, ast.FunctionDef) and node.name == "source_inputs"
        )
        identity_assignment = next(
            node
            for node in source_inputs.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "governance_test_expected"
                for target in node.targets
            )
        )
        governance_identities = ast.literal_eval(identity_assignment.value)
        self.assertEqual(
            len(governance_identities),
            len(gate.GOVERNANCE_TEST_RELATIVES),
        )
        repository = ROOT / "wafer-qeq-m4"
        for relative, expected in zip(
            gate.GOVERNANCE_TEST_RELATIVES,
            governance_identities,
            strict=True,
        ):
            data = (repository / relative).read_bytes()
            self.assertEqual(
                (len(data), hashlib.sha256(data).hexdigest()),
                expected,
                relative,
            )
        contract = copy.deepcopy(gate.EXPECTED_CONTAINER_BIND_LEDGER_FIXED)
        for role in gate.READ_ONLY_CONTAINER_BIND_ROLES:
            contract[role]["write_open_rejected"] = True
            contract[role]["write_open_errno"] = {"name": "EACCES", "number": 13}
        contract["contained_home_mount"] = _home_mount()
        self.assertIs(BUILDER.validate_probe_bind_contract(gate, contract), contract)
        governance_commit = "1" * 40
        payload = b"waferqeq-q4-unbound-control-11111111\n"
        self.assertEqual(len(payload), 37)
        control_snapshot = {
            "present": True,
            "symlink": False,
            "type": "regular",
            "mode": "0400",
            "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "device_inode": "2049:7312",
        }
        contract["contained_home_mount"]["host_home_control"] = {
            "path": (
                "/home/ubuntu/waferqeq-q4-unbound-control-11111111-attempt-005.txt"
            ),
            "inside_visible": False,
            "before": copy.deepcopy(control_snapshot),
            "after": copy.deepcopy(control_snapshot),
            "host_unchanged_after_probe": True,
        }
        junit_sha256 = "2" * 64
        persistence: dict[str, object] = {"both_persisted_and_host_rehashed": True}
        for name, path_role, digest in (
            ("qualified_output", "qualified-output-probe", "3" * 64),
            ("focused_tests_junit", "focused-tests-junit", junit_sha256),
        ):
            persistence[name] = {
                "path_role": path_role,
                "inside_bytes": 100,
                "inside_sha256": digest,
                "host_bytes": 100,
                "host_sha256": digest,
                "persisted": True,
                "host_rehashed": True,
            }
        contract["repository_root_persistence"] = persistence
        gate._validate_container_bind_contract(
            contract,
            junit_sha256,
            governance_commit,
        )

    def test_source_has_no_process_network_or_deletion_capability(self) -> None:
        allowed_import_roots = {
            "__future__",
            "argparse",
            "collections",
            "dataclasses",
            "datetime",
            "errno",
            "hashlib",
            "json",
            "os",
            "pathlib",
            "re",
            "stat",
            "sys",
            "types",
            "typing",
            "xml",
        }
        imported: set[str] = set()
        forbidden_attributes = {
            "execv",
            "execve",
            "fork",
            "kill",
            "popen",
            "remove",
            "rename",
            "replace",
            "rmdir",
            "spawnl",
            "spawnle",
            "spawnlp",
            "spawnlpe",
            "spawnv",
            "spawnve",
            "spawnvp",
            "spawnvpe",
            "system",
            "unlink",
        }
        observed_forbidden: list[str] = []
        for node in ast.walk(TREE):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".", 1)[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".", 1)[0])
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in forbidden_attributes
            ):
                observed_forbidden.append(node.func.attr)
        self.assertLessEqual(imported, allowed_import_roots)
        self.assertEqual(observed_forbidden, [])
        self.assertNotIn("subprocess", imported)
        self.assertNotIn("socket", imported)

    def test_write_new_requires_exclusive_creation(self) -> None:
        function = next(
            node
            for node in TREE.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == "write_new"
        )
        attributes = {
            node.attr for node in ast.walk(function) if isinstance(node, ast.Attribute)
        }
        constants = {
            node.value
            for node in ast.walk(function)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }
        self.assertIn("O_EXCL", attributes)
        self.assertIn("O_NOFOLLOW", constants)
        self.assertNotIn("replace", attributes)
        self.assertNotIn("rename", attributes)
        self.assertNotIn("unlink", attributes)

    def test_mountinfo_round_trip_preserves_raw_line_and_decodes_paths(self) -> None:
        home = _home_mount()
        entry = home["mountinfo"]
        self.assertEqual(entry["root"], "/private root")
        self.assertEqual(entry["mount_point"], "/home/ubuntu")
        self.assertEqual(entry["mount_source"], "-")
        self.assertEqual(entry["mount_options"], ["rw", "nosuid", "nodev"])
        self.assertEqual(
            entry["raw_line_sha256"],
            hashlib.sha256(entry["raw_line"].encode("utf-8")).hexdigest(),
        )

    def test_mountinfo_rejects_unknown_escape_and_noncanonical_spacing(self) -> None:
        bad_escape = r"124 113 0:98 /bad\777root /home/ubuntu rw - tmpfs tmpfs rw"
        with self.assertRaisesRegex(BUILDER.Q4Error, "unsupported kernel escape"):
            BUILDER.parse_mountinfo_line(bad_escape)
        double_space = "124  113 0:98 / /home/ubuntu rw - tmpfs tmpfs rw"
        with self.assertRaisesRegex(BUILDER.Q4Error, "structure differs"):
            BUILDER.parse_mountinfo_line(double_space)

    def test_probe_ledger_reparses_raw_mountinfo_and_rejects_tamper(self) -> None:
        gate = _ProbeGate()
        record = copy.deepcopy(gate.EXPECTED_CONTAINER_BIND_LEDGER_FIXED)
        record["contained_home_mount"] = _home_mount()
        self.assertIs(BUILDER.validate_probe_bind_contract(gate, record), record)
        tampered = copy.deepcopy(record)
        tampered["contained_home_mount"]["mountinfo"]["raw_line_sha256"] = "0" * 64
        with self.assertRaisesRegex(BUILDER.Q4Error, "raw mountinfo"):
            BUILDER.validate_probe_bind_contract(gate, tampered)
        ambiguous = copy.deepcopy(record)
        raw_line = (
            "124 113 0:98 / /home/ubuntu ro,rw,nosuid - tmpfs tmpfs rw,size=65536k"
        )
        ambiguous["contained_home_mount"]["mountinfo"] = BUILDER.parse_mountinfo_line(
            raw_line
        )
        with self.assertRaisesRegex(BUILDER.Q4Error, "ro/rw state"):
            BUILDER.validate_probe_bind_contract(gate, ambiguous)

    def test_host_record_binds_exact_mount_snapshot_and_control(self) -> None:
        root = Path("/harness/root")
        mount_path = root / BUILDER.EVIDENCE_RELATIVE / "records/mount-probe.json"
        mount_snap = _snapshot(mount_path, {"mount": "exact"})
        control_snapshot = {
            "present": True,
            "symlink": False,
            "type": "regular",
            "mode": "0400",
            "bytes": 37,
            "sha256": "1" * 64,
            "device_inode": "2049:7312",
        }
        control = {
            "path": str(BUILDER.UNBOUND_CONTROL_PATH),
            "inside_visible": False,
            "before": copy.deepcopy(control_snapshot),
            "after": copy.deepcopy(control_snapshot),
            "host_unchanged_after_probe": True,
        }
        gate = _HostGate(control)
        record = {
            "schema": "waferqeq.m4-run002-q4-home-containment-host-evidence-v1",
            "version": 1,
            "status": "host-home-control-authenticated-after-container-probe",
            "recorded_date_utc": "2026-08-17T12:34:56Z",
            "governance_commit": BUILDER.GOVERNANCE_COMMIT,
            "explicit_apptainer_bindpath": copy.deepcopy(
                gate.EXPECTED_CONTAINER_BIND_LEDGER_FIXED["explicit_apptainer_bindpath"]
            ),
            "host_home_control": control,
            "mount_record": {
                "path": str(mount_path.relative_to(root)),
                "bytes": mount_snap.size,
                "sha256": mount_snap.sha256,
                "host_rehashed": True,
            },
            "authority": copy.deepcopy(gate.EXPECTED_PREACTIVATION_AUTHORITY),
            "claim_boundary": gate.PREACTIVATION_CLAIM_BOUNDARY,
        }
        host_snap = _snapshot(
            root / BUILDER.EVIDENCE_RELATIVE / "records/home-containment-host.json",
            record,
        )
        actual_control, observed = BUILDER.validate_home_control_host_record(
            gate, host_snap, mount_snap, root
        )
        self.assertTrue(_typed_equal(actual_control, control))
        self.assertEqual(observed, record["recorded_date_utc"])

        spliced = copy.deepcopy(record)
        spliced["mount_record"]["sha256"] = "0" * 64
        spliced_snap = _snapshot(host_snap.path, spliced)
        with self.assertRaisesRegex(BUILDER.Q4Error, "mount-record binding"):
            BUILDER.validate_home_control_host_record(
                gate, spliced_snap, mount_snap, root
            )

        broadened = copy.deepcopy(record)
        broadened["explicit_apptainer_bindpath"]["host_home_root_entry_present"] = True
        broadened_snap = _snapshot(host_snap.path, broadened)
        with self.assertRaisesRegex(BUILDER.Q4Error, "APPTAINER bindpath"):
            BUILDER.validate_home_control_host_record(
                gate, broadened_snap, mount_snap, root
            )

    def test_replay_order_is_002_then_003_then_004_in_validator(self) -> None:
        validate = next(
            node
            for node in TREE.body
            if isinstance(node, ast.FunctionDef) and node.name == "validate_evidence"
        )
        text = ast.get_source_segment(SOURCE, validate)
        if text is None:
            self.fail("could not recover validate_evidence source")
        positions = [
            text.index("logs/q4-attempt002-failure-replay.stdout"),
            text.index("logs/q4-attempt003-failure-replay.stdout"),
            text.index("logs/q4-attempt004-failure-replay.stdout"),
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("attempt002_out.size != 506", text)
        self.assertIn("attempt003_out.size != 586", text)
        self.assertIn("attempt004_out.size != 679", text)


if __name__ == "__main__":
    unittest.main()
