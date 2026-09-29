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
BUILDER_PATH = ROOT / "m4-run002-q7-build-4082134d8c6b-v2.py"
QUALIFIER_PATH = ROOT / "m4-run002-q7-qualify-4082134d8c6b-attempt-009-v2.sh"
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
    name = "_waferqeq_attempt009_q7_builder_v2_adversarial"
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


def _function(name: str) -> ast.FunctionDef:
    return next(
        node
        for node in TREE.body
        if isinstance(node, ast.FunctionDef) and node.name == name
    )


def _assignment_literal(function: ast.FunctionDef, name: str) -> Any:
    assignment = next(
        node
        for node in function.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == name
            for target in node.targets
        )
    )
    value = copy.deepcopy(assignment.value)

    class _BuilderConstantResolver(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name) -> ast.expr:
            replacement = getattr(BUILDER, node.id, None)
            if type(replacement) in (str, int, bool, bytes):
                return ast.copy_location(ast.Constant(value=replacement), node)
            return node

    return ast.literal_eval(_BuilderConstantResolver().visit(value))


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
            and re.fullmatch(r"2026-08-18T[0-2][0-9]:[0-5][0-9]:[0-5][0-9]Z", value)
            is not None
        )

    def _validate_host_home_control(
        self,
        value: object,
        expected_path: str,
        expected_payload: bytes,
    ) -> None:
        if (
            expected_path != BUILDER.UNBOUND_CONTROL_PATH.as_posix()
            or expected_payload != b"waferqeq-q7-unbound-control-4082134d8c6b\n"
            or not _typed_equal(value, self.control)
        ):
            raise ValueError("host control differs")

    @staticmethod
    def _validate_qualification_namespace(
        value: object,
        governance_commit: str,
    ) -> tuple[str, str, bytes]:
        if (
            value != BUILDER.QUALIFICATION_NAMESPACE
            or governance_commit != BUILDER.GOVERNANCE_COMMIT
        ):
            raise ValueError("qualification namespace differs")
        return (
            BUILDER.EVIDENCE_RELATIVE.as_posix(),
            BUILDER.UNBOUND_CONTROL_PATH.as_posix(),
            b"waferqeq-q7-unbound-control-4082134d8c6b\n",
        )


def _snapshot(path: Path, value: dict[str, object]) -> Any:
    data = BUILDER.canonical(value)
    return BUILDER.Snapshot(
        path=path,
        data=data,
        sha256=hashlib.sha256(data).hexdigest(),
        size=len(data),
        mode=0o600,
        nlink=1,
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


class BuilderQ7V2AdversarialTests(unittest.TestCase):
    def test_g12_content_commit_and_attempt009_namespace_are_frozen(self) -> None:
        self.assertEqual(BUILDER.GATE_BYTES, 123462)
        self.assertEqual(BUILDER.WRAPPER_BYTES, 114319)
        self.assertEqual(BUILDER.FOCUSED_TEST_COUNT, 583)
        self.assertEqual(
            BUILDER.GOVERNANCE_COMMIT,
            "4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e",
        )
        self.assertEqual(
            BUILDER.GOVERNANCE_TREE,
            "b5205b43444c042836e550c5dd0378aaaa954ea5",
        )
        self.assertEqual(
            BUILDER.GOVERNANCE_PARENT_COMMIT,
            "46a24df40d176eef849b004d0426399073ddb784",
        )
        self.assertEqual(BUILDER.G11_COMMIT, BUILDER.GOVERNANCE_PARENT_COMMIT)
        self.assertEqual(
            BUILDER.GOVERNANCE_BUNDLE_NAME,
            "wafer-qeq-m4-g12-4082134d8c6b.bundle",
        )
        self.assertEqual(BUILDER.GOVERNANCE_BUNDLE_BYTES, 3704752)
        self.assertEqual(
            BUILDER.GOVERNANCE_BUNDLE_SHA256,
            "535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90",
        )
        self.assertIsNotNone(re.fullmatch(r"[0-9a-f]{40}", BUILDER.GOVERNANCE_COMMIT))
        self.assertIsNotNone(re.fullmatch(r"[0-9a-f]{40}", BUILDER.GOVERNANCE_TREE))
        self.assertIsNotNone(
            re.fullmatch(r"[0-9a-f]{64}", BUILDER.GOVERNANCE_BUNDLE_SHA256)
        )
        self.assertNotIn("PENDING", SOURCE)
        self.assertEqual(
            BUILDER.REPOSITORY_ROOT_PATH.as_posix(),
            "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-009",
        )
        self.assertEqual(
            BUILDER.EVIDENCE_RELATIVE.as_posix(),
            "results/m4-run002-q7-preactivation-4082134d8c6b-attempt-009",
        )
        self.assertEqual(
            BUILDER.UNBOUND_CONTROL_PATH.as_posix(),
            "/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-009.txt",
        )
        self.assertEqual(
            BUILDER.QUALIFICATION_NAMESPACE, {"attempt": 9, "series": "q7"}
        )
        self.assertTrue(str(BUILDER.OUTPUT_RELATIVE).endswith("preactivation_v7.json"))
        BUILDER.validate_governance_constants()
        frozen_namespace = BUILDER.QUALIFICATION_NAMESPACE
        try:
            BUILDER.QUALIFICATION_NAMESPACE = {"attempt": 8, "series": "q7"}
            with self.assertRaisesRegex(
                BUILDER.Q4Error, "Q7 qualification namespace constant differs"
            ):
                BUILDER.validate_governance_constants()
        finally:
            BUILDER.QUALIFICATION_NAMESPACE = frozen_namespace

        qualifier_source = QUALIFIER_PATH.read_text(encoding="utf-8")
        self.assertIn(
            "readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-"
            "4082134d8c6b-attempt-009'",
            qualifier_source,
        )
        self.assertIn(
            "readonly EXPECTED_BUILDER_SHA256='"
            "22d6e041d89bfc14734f38f8f4490966fede23e801716486c0acf3b83a52643b'",
            qualifier_source,
        )
        self.assertIn(
            "post-builder-one-shot-state.json' ]] || die 'Preserved successful "
            "attempt-007 SCRATCH inventory differs from the canonical exact "
            "eight-entry tree.'",
            qualifier_source,
        )
        self.assertEqual(
            qualifier_source.count("run_scratch_logged q7-attempt008-failure-replay 0"),
            1,
        )
        scratch_create = qualifier_source.index('/usr/bin/mkdir -m 700 -- "${SCRATCH}"')
        pre_scratch_process_check = qualifier_source.index(
            "verify_no_prohibited_processes_before_scratch\n"
        )
        replay = qualifier_source.index(
            "run_scratch_logged q7-attempt008-failure-replay 0"
        )
        root_create = qualifier_source.index('/usr/bin/mkdir -m 700 -- "${ROOT}"')
        self.assertEqual(
            qualifier_source.count("verify_no_prohibited_processes_before_scratch\n"),
            1,
        )
        self.assertIn('[[ "${pid}" == "$$" ]] && continue', qualifier_source)
        self.assertIn(
            "'m4-run002-(q4|q7)-qualify-[^[:space:]]+[.]sh'",
            qualifier_source,
        )
        self.assertIn(
            "'m4-run002-(q4|q7)-build-[^[:space:]]+[.]py'",
            qualifier_source,
        )
        self.assertIn(
            "verify_no_prohibited_processes_before_scratch\n"
            '/usr/bin/mkdir -m 700 -- "${SCRATCH}"',
            qualifier_source,
        )
        scan_start = qualifier_source.index(
            "verify_no_prohibited_processes_before_scratch() {"
        )
        scan_end = qualifier_source.index("\n}\n\nprocess_census()", scan_start)
        scan_source = qualifier_source[scan_start:scan_end]
        for required in (
            'process_snapshot="$(/usr/bin/ps -ww -eo pid=,ppid=,args=)"',
            "Malformed row in the pre-SCRATCH process snapshot.",
            '[[ "${pid}" == "$$" ]] && continue',
            'for index in "${!PRE_SCRATCH_PROCESS_PATTERNS[@]}"; do',
            'relevant+=("${PRE_SCRATCH_PROCESS_CLASSES[index]}|${pid}|${ppid}|${args}")',
            '[[ "${valid_rows}" -gt 0 ]]',
            '[[ "${#relevant[@]}" -ne 0 ]]',
            "QUALIFICATION_PROCESS_CONFLICT:",
        ):
            self.assertIn(required, scan_source)
        for forbidden in ("/usr/bin/mkdir", "/usr/bin/touch", "/usr/bin/rm"):
            self.assertNotIn(forbidden, scan_source)
        self.assertLess(pre_scratch_process_check, scratch_create)
        self.assertLess(scratch_create, replay)
        self.assertLess(replay, root_create)
        self.assertIn(
            "Final attempt-009 SCRATCH log inventory differs from the exact "
            "nine-file contract.",
            qualifier_source,
        )
        self.assertIn(
            "Attempt-009 package inventory differs from the exact fourteen-file "
            "contract.",
            qualifier_source,
        )

    def test_frozen_builder_identities_match_the_actual_g12_candidate(self) -> None:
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
        name = "_waferqeq_g12_gate_builder_integration"
        spec = importlib.util.spec_from_file_location(name, GATE_PATH)
        if spec is None or spec.loader is None:
            self.fail("could not construct G12 gate import specification")
        gate = importlib.util.module_from_spec(spec)
        sys.modules[name] = gate
        try:
            spec.loader.exec_module(gate)
        finally:
            sys.modules.pop(name, None)
        self.assertEqual(gate.EXPECTED_FOCUSED_TEST_COUNT, BUILDER.FOCUSED_TEST_COUNT)
        self.assertEqual(len(gate.EXPECTED_FOCUSED_MODULES), 26)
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
        evidence_relative, control_path, payload = (
            gate._validate_qualification_namespace(
                {"attempt": 9, "series": "q7"},
                governance_commit,
            )
        )
        self.assertEqual(
            evidence_relative,
            "results/m4-run002-q7-preactivation-111111111111-attempt-009",
        )
        self.assertEqual(len(payload), 41)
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
            "path": control_path,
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
            control_path,
            payload,
        )

    def test_host_bundle_identity_matches_frozen_builder_constants(self) -> None:
        bundle = ROOT / BUILDER.GOVERNANCE_BUNDLE_NAME
        data = bundle.read_bytes()
        self.assertEqual(len(data), BUILDER.GOVERNANCE_BUNDLE_BYTES)
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            BUILDER.GOVERNANCE_BUNDLE_SHA256,
        )

    def test_evidence_inventory_is_exact_for_attempt009(self) -> None:
        collect = _function("collect_evidence")
        record_names = _assignment_literal(collect, "record_names")
        bases = _assignment_literal(collect, "bases")
        tmp_names = _assignment_literal(collect, "tmp_names")
        self.assertEqual(
            record_names,
            {
                "focused-tests.junit.xml",
                BUILDER.HOME_CONTROL_HOST_RECORD_NAME,
                "host-machine-identity.json",
                "host-only.json",
                "process-census-pre.json",
                "process-census-post.json",
                "mount-probe.json",
                "qualified-output-probe.json",
                "host-parity.json",
                "one-shot-state-host.json",
            },
        )
        self.assertEqual(
            bases,
            {
                "bash-syntax",
                "pytest",
                "junit-verify",
                "failure-replay",
                "q4-attempt002-failure-replay",
                "q4-attempt003-failure-replay",
                "q4-attempt004-failure-replay",
                "q4-attempt005-failure-replay",
                "q4-attempt006-failure-replay",
                "host-only",
                "inactive-gate",
                "mount-probe",
            },
        )
        self.assertEqual(len(bases) * 3 + (len(bases) - 1) + 3, 50)
        self.assertEqual(
            tmp_names,
            {
                "g12-changes.actual",
                "g12-changes.expected",
                "g11-changes.actual",
                "g11-changes.expected",
                "g10-changes.actual",
                "g10-changes.expected",
                "g9-changes.actual",
                "g9-changes.expected",
                "g8-changes.actual",
                "g8-changes.expected",
                "g7-changes.actual",
                "g7-changes.expected",
                "g6-changes.actual",
                "g6-changes.expected",
                "g5-changes.actual",
                "g5-changes.expected",
                "g4r-changes.actual",
                "g4r-changes.expected",
                "g4-changes.actual",
                "g4-changes.expected",
                "pe-before.csl",
                "pe-reverse-normalized.csl",
                "pre-builder-utc.txt",
            },
        )

    def test_g12_g11_g10_and_g9_change_ledgers_are_exact_and_c_sorted(self) -> None:
        function = _function("validate_diff_ledgers")
        g12_actual = _assignment_literal(function, "g12_entries")
        g12_expected = (
            (
                "A",
                (
                    "experiments/006_cho105_sparse_wse/"
                    "M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_2026-08-19.md"
                ),
            ),
            (
                "M",
                "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
            ),
            (
                "M",
                "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
            ),
            ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
            ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
        )
        self.assertEqual(g12_actual, g12_expected)
        self.assertEqual(
            [path for _status, path in g12_actual],
            sorted(path for _status, path in g12_actual),
        )
        g11_actual = _assignment_literal(function, "g11_entries")
        g11_expected = (
            (
                "A",
                (
                    "experiments/006_cho105_sparse_wse/"
                    "M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_2026-08-19.md"
                ),
            ),
            (
                "M",
                "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
            ),
            (
                "M",
                "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
            ),
            (
                "A",
                (
                    "provenance/protocol_freezes/"
                    "m4_sparse_multicast_run002_activation_repair_v1.json"
                ),
            ),
            ("M", "tests/test_experiment006_m4_preregistration_amendment_3.py"),
            ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
            (
                "A",
                (
                    "tests/test_experiment006_m4_run002_"
                    "activation_receipt_provenance_erratum.py"
                ),
            ),
            (
                "M",
                "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py",
            ),
            ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
        )
        self.assertEqual(g11_actual, g11_expected)
        self.assertEqual(
            [path for _status, path in g11_actual],
            sorted(path for _status, path in g11_actual),
        )
        g10_actual = _assignment_literal(function, "g10_entries")
        g10_expected = (
            (
                "M",
                "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
            ),
            (
                "M",
                "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
            ),
            ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
            ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
        )
        self.assertEqual(g10_actual, g10_expected)
        self.assertEqual(
            [path for _status, path in g10_actual],
            sorted(path for _status, path in g10_actual),
        )
        g9_actual = _assignment_literal(function, "g9_entries")
        g9_expected = (
            (
                "A",
                (
                    "experiments/006_cho105_sparse_wse/"
                    "M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_2026-08-18.md"
                ),
            ),
            (
                "M",
                "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
            ),
            (
                "M",
                "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
            ),
            (
                "A",
                (
                    "provenance/m4/"
                    "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"
                ),
            ),
            ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
            (
                "A",
                (
                    "tests/test_experiment006_m4_run002_"
                    "container_machine_id_semantics_erratum.py"
                ),
            ),
            (
                "A",
                "tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py",
            ),
            ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
            (
                "A",
                (
                    "tools/verify_m4_run002_q4_attempt006_"
                    "container_machine_id_failure_closure.py"
                ),
            ),
        )
        self.assertEqual(g9_actual, g9_expected)
        self.assertEqual(
            [path for _status, path in g9_actual],
            sorted(path for _status, path in g9_actual),
        )

    def test_gate_v7_source_custody_and_round_trip_signature_are_exact(self) -> None:
        source_text = ast.get_source_segment(SOURCE, _function("source_inputs"))
        candidate = _function("validate_candidate")
        record_text = ast.get_source_segment(SOURCE, _function("record_value"))
        if source_text is None or record_text is None:
            self.fail("could not recover builder source segments")
        for key in (
            "run001_failure_verifier_v1",
            "run001_failure_verifier_v2",
            "q4_attempt005_failure_closure",
            "q4_attempt005_failure_verifier",
            "q4_attempt006_failure_closure",
            "q4_attempt006_failure_verifier",
            "run001_replay_isolation_semantics_erratum",
            "container_machine_id_semantics_erratum",
            "historical_inactive_amendment3",
            "inactive_activation_repair_receipt",
            "prior_active_amendment_3_receipt",
            "activation_receipt_provenance_erratum",
            "q7_qualification_namespace_erratum",
        ):
            self.assertIn(f'"{key}"', source_text)
        self.assertNotIn('"run001_failure_verifier":', source_text)
        calls = [
            node
            for node in ast.walk(candidate)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "_validate_preactivation"
        ]
        self.assertEqual(len(calls), 1)
        keywords = {item.arg for item in calls[0].keywords}
        self.assertTrue(
            {
                "failure_verifier_v1_snapshot",
                "failure_verifier_v2_snapshot",
                "q4_attempt005_failure_closure_snapshot",
                "q4_attempt005_failure_verifier_snapshot",
                "q4_attempt006_failure_closure_snapshot",
                "q4_attempt006_failure_verifier_snapshot",
                "run001_replay_isolation_semantics_erratum_snapshot",
                "container_machine_id_semantics_erratum_snapshot",
                "prior_active_amendment_3_receipt_snapshot",
                "activation_receipt_provenance_erratum_snapshot",
                "q7_qualification_namespace_erratum_snapshot",
            }
            <= keywords
        )
        self.assertIn('"version": 7', record_text)
        self.assertIn('"q4_attempt005_failure_closure_replay"', record_text)
        self.assertIn('"q4_attempt006_failure_closure_replay"', record_text)
        self.assertIn('"host_machine_identity_evidence"', record_text)
        self.assertIn('"qualification_namespace": QUALIFICATION_NAMESPACE', record_text)

    def test_summaries_bind_tree_and_host_bundle_without_broadening_cli(self) -> None:
        required = {
            "governance_bundle_bytes",
            "governance_bundle_name",
            "governance_bundle_sha256",
            "governance_commit",
            "governance_tree",
        }
        for name in ("run_probe", "run_build"):
            segment = ast.get_source_segment(SOURCE, _function(name))
            if segment is None:
                self.fail(f"could not recover {name} source")
            for key in required:
                self.assertIn(f'"{key}"', segment)
        parse_text = ast.get_source_segment(SOURCE, _function("parse_args"))
        if parse_text is None:
            self.fail("could not recover parse_args source")
        self.assertNotIn("--governance-tree", parse_text)
        self.assertNotIn("--bundle", parse_text)
        self.assertEqual(parse_text.count("--host-machine-identity-evidence"), 1)

    def test_builder_record_round_trips_through_the_frozen_g12_gate(self) -> None:
        name = "_waferqeq_g12_gate_builder_round_trip"
        spec = importlib.util.spec_from_file_location(name, GATE_PATH)
        if spec is None or spec.loader is None:
            self.fail("could not construct G12 gate import specification")
        gate = importlib.util.module_from_spec(spec)
        sys.modules[name] = gate
        try:
            spec.loader.exec_module(gate)
        finally:
            sys.modules.pop(name, None)
        repository = ROOT / "wafer-qeq-m4"
        gate_snapshot = BUILDER.snapshot(GATE_PATH)
        inputs, source_snapshots = BUILDER.source_inputs(
            repository,
            gate,
            gate_snapshot,
        )
        junit_sha256 = "a" * 64
        evidence_relative, expected_control_path, payload = (
            gate._validate_qualification_namespace(
                BUILDER.QUALIFICATION_NAMESPACE,
                BUILDER.GOVERNANCE_COMMIT,
            )
        )
        self.assertEqual(evidence_relative, BUILDER.EVIDENCE_RELATIVE.as_posix())
        self.assertEqual(expected_control_path, BUILDER.UNBOUND_CONTROL_PATH.as_posix())
        self.assertEqual(len(payload), 41)
        control_snapshot = {
            "present": True,
            "symlink": False,
            "type": "regular",
            "mode": "0400",
            "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "device_inode": "2049:7312",
        }
        contract = copy.deepcopy(gate.EXPECTED_CONTAINER_BIND_LEDGER_FIXED)
        for role in gate.READ_ONLY_CONTAINER_BIND_ROLES:
            contract[role]["write_open_rejected"] = True
            contract[role]["write_open_errno"] = {
                "name": "EACCES",
                "number": 13,
            }
        contract["contained_home_mount"] = {
            **_home_mount(),
            "host_home_control": {
                "path": BUILDER.UNBOUND_CONTROL_PATH.as_posix(),
                "inside_visible": False,
                "before": copy.deepcopy(control_snapshot),
                "after": copy.deepcopy(control_snapshot),
                "host_unchanged_after_probe": True,
            },
        }
        persistence: dict[str, object] = {"both_persisted_and_host_rehashed": True}
        for artifact, role, digest in (
            ("qualified_output", "qualified-output-probe", "e" * 64),
            ("focused_tests_junit", "focused-tests-junit", junit_sha256),
        ):
            persistence[artifact] = {
                "path_role": role,
                "inside_bytes": 23,
                "inside_sha256": digest,
                "host_bytes": 23,
                "host_sha256": digest,
                "persisted": True,
                "host_rehashed": True,
            }
        contract["repository_root_persistence"] = persistence

        def replay(
            stdout_bytes: int, stdout_sha256: str, result: object
        ) -> dict[str, object]:
            return {
                "passed": True,
                "exit_status": 0,
                "stdout_bytes": stdout_bytes,
                "stdout_sha256": stdout_sha256,
                "stderr_sha256": gate.EXPECTED_EMPTY_SHA256,
                "result": copy.deepcopy(result),
            }

        def census(timestamp: str) -> dict[str, object]:
            return {
                "observed_date_utc": timestamp,
                "observation_scope": gate.POINT_IN_TIME_PROCESS_SCOPE,
                "command": "ps -ww -eo pid=,ppid=,args=",
                "relevant_process_count": 0,
                "relevant_processes": [],
            }

        state = {
            "observed_date_utc": "2026-08-18T12:34:54Z",
            "observation_scope": gate.POINT_IN_TIME_FILESYSTEM_SCOPE,
            "run001_claim": copy.deepcopy(gate.EXPECTED_RUN001_CLAIM),
            "run002_claim": copy.deepcopy(gate.EXPECTED_RUN002_CLAIM_ABSENCE),
            "run002_results_root": copy.deepcopy(gate.EXPECTED_RUN002_RESULTS_ABSENCE),
        }
        ledger = {
            "tests": {
                "count": 583,
                "failures": 0,
                "errors": 0,
                "skipped": 0,
            },
            "junit_sha256": junit_sha256,
            "failure_replay": replay(
                613,
                gate.EXPECTED_FAILURE_REPLAY_STDOUT_SHA256,
                gate.EXPECTED_RUN001_FAILURE_REPLAY,
            ),
            "q4_attempt002_failure_closure_replay": replay(
                506,
                gate.EXPECTED_Q4_ATTEMPT002_FAILURE_REPLAY_STDOUT_SHA256,
                gate.EXPECTED_Q4_ATTEMPT002_FAILURE_REPLAY,
            ),
            "q4_attempt003_failure_closure_replay": replay(
                586,
                gate.EXPECTED_Q4_ATTEMPT003_FAILURE_REPLAY_STDOUT_SHA256,
                gate.EXPECTED_Q4_ATTEMPT003_FAILURE_REPLAY,
            ),
            "q4_attempt004_failure_closure_replay": replay(
                gate.EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY_STDOUT_BYTES,
                gate.EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY_STDOUT_SHA256,
                gate.EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY,
            ),
            "q4_attempt005_failure_closure_replay": replay(
                gate.EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_BYTES,
                gate.EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_SHA256,
                gate.EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY,
            ),
            "q4_attempt006_failure_closure_replay": replay(
                gate.EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_BYTES,
                gate.EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_SHA256,
                gate.EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY,
            ),
            "host_oracle": copy.deepcopy(gate.EXPECTED_HOST_ORACLE),
            "host_sha256": gate.EXPECTED_HOST_ONLY_SHA256,
            "host_machine_identity_evidence": {},
            "inactive": {
                "rejected": True,
                "exit_status": 1,
                "error_contains": "ValueError: activation repair receipt is inactive",
                "stdout_sha256": "b" * 64,
                "stderr_sha256": "c" * 64,
                "exit_status_sha256": "d" * 64,
            },
            "census": {
                "pre": census("2026-08-18T12:34:53Z"),
                "post": census("2026-08-18T12:34:55Z"),
            },
            "one_shot_state": state,
            "container_bind_contract": contract,
        }
        host_machine_record = {
            "authority": copy.deepcopy(gate.EXPECTED_PREACTIVATION_AUTHORITY),
            "claim_boundary": gate.HOST_MACHINE_IDENTITY_EVIDENCE_CLAIM_BOUNDARY,
            "governance_commit": BUILDER.GOVERNANCE_COMMIT,
            "host_machine_identity": copy.deepcopy(gate.EXPECTED_HOST_MACHINE_IDENTITY),
            "observation_scope": gate.POINT_IN_TIME_FILESYSTEM_SCOPE,
            "observed_date_utc": "2026-08-18T12:34:52Z",
            "schema": gate.HOST_MACHINE_IDENTITY_EVIDENCE_SCHEMA,
            "status": gate.HOST_MACHINE_IDENTITY_EVIDENCE_STATUS,
            "version": 1,
        }
        host_machine_data = BUILDER.canonical(host_machine_record)
        ledger["host_machine_identity_evidence"] = {
            "path": (
                BUILDER.EVIDENCE_RELATIVE / "records/host-machine-identity.json"
            ).as_posix(),
            "bytes": len(host_machine_data),
            "sha256": hashlib.sha256(host_machine_data).hexdigest(),
            "host_rehashed": True,
            "record": host_machine_record,
        }
        record = BUILDER.record_value(
            gate,
            "2026-08-18T12:34:56Z",
            inputs,
            ledger,
            state,
        )
        BUILDER.validate_candidate(
            gate,
            record,
            BUILDER.canonical(record),
            repository / BUILDER.OUTPUT_RELATIVE,
            source_snapshots,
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
        text = ast.get_source_segment(SOURCE, function)
        if text is None:
            self.fail("could not recover write_new source")
        self.assertIn("0o600", text)
        build_text = ast.get_source_segment(SOURCE, _function("run_build"))
        if build_text is None:
            self.fail("could not recover run_build source")
        self.assertEqual(build_text.count("write_new("), 1)

    def test_python_isolation_is_immutable_but_visible_pythonpath_is_permitted(
        self,
    ) -> None:
        isolation = ast.get_source_segment(SOURCE, _function("require_isolated_python"))
        environment = ast.get_source_segment(SOURCE, _function("environment"))
        if isolation is None or environment is None:
            self.fail("could not recover isolation source")
        for required in (
            "sys.flags.isolated != 1",
            "sys.flags.ignore_environment != 1",
            "sys.flags.no_user_site != 1",
            "sys.flags.dont_write_bytecode != 1",
            "sys.dont_write_bytecode is not True",
        ):
            self.assertIn(required, isolation)
        self.assertNotIn('"PYTHONPATH"', environment)
        self.assertNotIn("/etc/machine-id", environment)
        self.assertNotIn("machine_id_sha256", environment)
        for rejected in (
            "PYTHONHOME",
            "PYTHONSTARTUP",
            "PYTHONINSPECT",
            "PYTHONUSERBASE",
        ):
            self.assertIn(f'"{rejected}"', environment)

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
            "bytes": 41,
            "sha256": hashlib.sha256(
                b"waferqeq-q7-unbound-control-4082134d8c6b\n"
            ).hexdigest(),
            "device_inode": "2049:7312",
        }
        control = {
            "path": BUILDER.UNBOUND_CONTROL_PATH.as_posix(),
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
            "recorded_date_utc": "2026-08-18T12:34:56Z",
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

    def test_replay_order_is_run001_then_002_003_004_005_006_in_validator(
        self,
    ) -> None:
        validate = next(
            node
            for node in TREE.body
            if isinstance(node, ast.FunctionDef) and node.name == "validate_evidence"
        )
        text = ast.get_source_segment(SOURCE, validate)
        if text is None:
            self.fail("could not recover validate_evidence source")
        positions = [
            text.index('ev["logs/failure-replay.stdout"]'),
            text.index("logs/q4-attempt002-failure-replay.stdout"),
            text.index("logs/q4-attempt003-failure-replay.stdout"),
            text.index("logs/q4-attempt004-failure-replay.stdout"),
            text.index("logs/q4-attempt005-failure-replay.stdout"),
            text.index("logs/q4-attempt006-failure-replay.stdout"),
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("replay_out.size != 613", text)
        self.assertIn("attempt002_out.size != 506", text)
        self.assertIn("attempt003_out.size != 586", text)
        self.assertIn("attempt004_out.size != 679", text)
        self.assertIn("EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_BYTES", text)
        self.assertIn("EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_SHA256", text)
        self.assertIn("EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY", text)
        self.assertIn("EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_BYTES", text)
        self.assertIn("EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_SHA256", text)
        self.assertIn("EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY", text)

    def test_host_machine_identity_is_record_only_and_fail_closed(self) -> None:
        self.assertNotIn("/etc/machine-id", SOURCE)
        self.assertNotIn("machine_id_sha256", SOURCE)
        validation = ast.get_source_segment(
            SOURCE,
            _function("validate_host_machine_identity_evidence"),
        )
        build = ast.get_source_segment(SOURCE, _function("run_build"))
        if validation is None or build is None:
            self.fail("could not recover host machine-identity validation source")
        for required in (
            '"records/host-machine-identity.json"',
            "snap.mode != 0o600",
            "snap.nlink != 1",
            "canonical(record) != snap.data",
            '"host_rehashed": True',
            "_validate_host_machine_identity_evidence",
        ):
            self.assertIn(required, validation)
        self.assertEqual(build.count("args.host_machine_identity_evidence"), 3)
        self.assertIn(
            'ev["records/host-machine-identity.json"].path != host_machine_path',
            build,
        )
        self.assertIn(
            "validate_host_machine_identity_chronology(",
            build,
        )

    def test_host_machine_identity_rejects_future_type_and_format_mutations(
        self,
    ) -> None:
        name = "_waferqeq_g10_gate_host_machine_adversarial"
        spec = importlib.util.spec_from_file_location(name, GATE_PATH)
        if spec is None or spec.loader is None:
            self.fail("could not construct G10 gate import specification")
        gate = importlib.util.module_from_spec(spec)
        sys.modules[name] = gate
        try:
            spec.loader.exec_module(gate)
        finally:
            sys.modules.pop(name, None)
        path = (
            BUILDER.REPOSITORY_ROOT_PATH
            / BUILDER.EVIDENCE_RELATIVE
            / "records/host-machine-identity.json"
        )

        def record(observed: object) -> dict[str, object]:
            return {
                "authority": copy.deepcopy(gate.EXPECTED_PREACTIVATION_AUTHORITY),
                "claim_boundary": gate.HOST_MACHINE_IDENTITY_EVIDENCE_CLAIM_BOUNDARY,
                "governance_commit": BUILDER.GOVERNANCE_COMMIT,
                "host_machine_identity": copy.deepcopy(
                    gate.EXPECTED_HOST_MACHINE_IDENTITY
                ),
                "observation_scope": gate.POINT_IN_TIME_FILESYSTEM_SCOPE,
                "observed_date_utc": observed,
                "schema": gate.HOST_MACHINE_IDENTITY_EVIDENCE_SCHEMA,
                "status": gate.HOST_MACHINE_IDENTITY_EVIDENCE_STATUS,
                "version": 1,
            }

        def snap(value: dict[str, object]) -> Any:
            data = BUILDER.canonical(value)
            return BUILDER.Snapshot(
                path=path,
                data=data,
                sha256=hashlib.sha256(data).hexdigest(),
                size=len(data),
                mode=0o600,
                nlink=1,
                device=1,
                inode=2,
                mtime_ns=3,
                ctime_ns=4,
            )

        valid = BUILDER.validate_host_machine_identity_evidence(
            gate,
            snap(record("2026-08-18T12:34:52Z")),
            BUILDER.REPOSITORY_ROOT_PATH,
        )
        BUILDER.validate_host_machine_identity_chronology(
            valid,
            "2026-08-18T12:34:53Z",
        )
        for bad in (7, "2026-08-18 12:34:52Z"):
            with (
                self.subTest(observed_date_utc=bad),
                self.assertRaises(BUILDER.Q4Error),
            ):
                BUILDER.validate_host_machine_identity_evidence(
                    gate,
                    snap(record(bad)),
                    BUILDER.REPOSITORY_ROOT_PATH,
                )
        future = BUILDER.validate_host_machine_identity_evidence(
            gate,
            snap(record("2026-08-19T12:34:52Z")),
            BUILDER.REPOSITORY_ROOT_PATH,
        )
        with self.assertRaises(BUILDER.Q4Error):
            BUILDER.validate_host_machine_identity_chronology(
                future,
                "2026-08-18T12:34:53Z",
            )


if __name__ == "__main__":
    unittest.main()
