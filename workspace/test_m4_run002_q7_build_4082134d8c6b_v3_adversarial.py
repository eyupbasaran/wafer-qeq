from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any, ClassVar

ROOT = Path(__file__).resolve().parent
BUILDER_PATH = ROOT / "m4-run002-q7-build-4082134d8c6b-v3.py"
QUALIFIER_PATH = ROOT / "m4-run002-q7-qualify-4082134d8c6b-attempt-010-v3.sh"
PACKAGE_BUILDER_PATH = ROOT / "q7-attempt010-build-package-v1.py"
PRIOR007_PRODUCER_PATH = ROOT / "m4-run002-q4-qualify-9c920868-attempt-007.sh"
PRIOR007_PRODUCER_BYTES = 146_266
PRIOR007_PRODUCER_SHA256 = (
    "cb5a6fa7f9e9d5977c77740d30bddde2dc2e6a59083c586da6e47b26def1635d"
)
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
    name = "_waferqeq_attempt010_q7_builder_v3_adversarial"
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


def _load_package_builder() -> ModuleType:
    name = "_waferqeq_attempt010_q7_package_builder_v1_adversarial"
    spec = importlib.util.spec_from_file_location(name, PACKAGE_BUILDER_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("could not construct package-builder import specification")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module


BUILDER = _load_builder()
PACKAGE_BUILDER = _load_package_builder()
SOURCE = BUILDER_PATH.read_text(encoding="utf-8", errors="strict")
TREE = ast.parse(SOURCE, filename=str(BUILDER_PATH))
QUALIFIER_SOURCE = QUALIFIER_PATH.read_text(encoding="utf-8", errors="strict")
PACKAGE_BUILDER_SOURCE = PACKAGE_BUILDER_PATH.read_text(
    encoding="utf-8", errors="strict"
)


def _embedded_prior007_validator_source() -> str:
    function_start = QUALIFIER_SOURCE.index(
        "verify_prior_attempt007_post_builder_record() {"
    )
    start_marker = '"${HOST_PYTHON}" -I -B -c \'\n'
    start = QUALIFIER_SOURCE.index(start_marker, function_start) + len(start_marker)
    end_marker = '\n\' "${record_path}"'
    end = QUALIFIER_SOURCE.index(end_marker, start)
    return QUALIFIER_SOURCE[start:end]


def _prior007_validator() -> Any:
    embedded_source = _embedded_prior007_validator_source()
    embedded_tree = ast.parse(embedded_source, filename="<prior007-validator>")
    required = {
        "fail",
        "reject_duplicates",
        "reject_float",
        "reject_constant",
        "validate_prior007_record_bytes",
    }
    functions = [
        node
        for node in embedded_tree.body
        if isinstance(node, ast.FunctionDef) and node.name in required
    ]
    if {node.name for node in functions} != required:
        raise AssertionError("embedded prior007 validator function set differs")
    validator_tree = ast.Module(body=functions, type_ignores=[])
    ast.fix_missing_locations(validator_tree)
    namespace: dict[str, Any] = {"json": json, "re": re}
    exec(  # noqa: S102 -- executes only the AST-filtered frozen validator functions.
        compile(validator_tree, "<prior007-validator>", "exec"), namespace
    )
    return namespace["validate_prior007_record_bytes"]


def _prior007_authentic_bytes() -> bytes:
    source = PRIOR007_PRODUCER_PATH.read_bytes()
    if (
        len(source) != PRIOR007_PRODUCER_BYTES
        or hashlib.sha256(source).hexdigest() != PRIOR007_PRODUCER_SHA256
    ):
        raise AssertionError("frozen attempt007 historical producer identity differs")
    lines = source.decode("ascii", errors="strict").splitlines()
    observation_match = re.fullmatch(
        r"  printf '(\{\"observed_date_utc\":\"%s\".*\})' \"\$\{observed\}\"",
        lines[1620],
    )
    if observation_match is None:
        raise AssertionError("attempt007 producer line 1621 differs")
    for line_number, expected in (
        (
            1975,
            (
                'FINAL_ONE_SHOT="$(one_shot_observation)" || die \'Could not capture '
                "final host one-shot state.'"
            ),
        ),
        (1977, 'assert_absent "${SCRATCH}/post-builder-one-shot-state.json"'),
        (
            1979,
            '  "${FINAL_ONE_SHOT}" >"${SCRATCH}/post-builder-one-shot-state.json"',
        ),
    ):
        if lines[line_number - 1] != expected:
            raise AssertionError(f"attempt007 producer line {line_number} differs")
    wrapper_match = re.fullmatch(
        r"printf '(\{\"observation\":%s,\"scope\":.*\}\\n)' \\",
        lines[1977],
    )
    if wrapper_match is None:
        raise AssertionError("attempt007 producer line 1978 differs")
    observation = observation_match.group(1).replace("%s", "2026-08-20T10:30:18Z", 1)
    wrapper = wrapper_match.group(1).replace("%s", observation, 1)
    return wrapper.replace(r"\n", "\n").encode("ascii")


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


class BuilderQ7V3AdversarialTests(unittest.TestCase):
    def test_g12_content_commit_and_attempt010_namespace_are_frozen(self) -> None:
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
            "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010",
        )
        self.assertEqual(
            BUILDER.EVIDENCE_RELATIVE.as_posix(),
            "results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010",
        )
        self.assertEqual(
            BUILDER.UNBOUND_CONTROL_PATH.as_posix(),
            "/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt",
        )
        self.assertEqual(
            BUILDER.QUALIFICATION_NAMESPACE, {"attempt": 10, "series": "q7"}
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

        qualifier_source = QUALIFIER_SOURCE
        self.assertIn(
            "readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-"
            "4082134d8c6b-attempt-010'",
            qualifier_source,
        )
        self.assertIn(
            "readonly EXPECTED_BUILDER_SHA256='"
            "4444380431860378554146b0875a1cef161edc7a17e7a3c16fa354f88a2bfdee'",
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
        self.assertEqual(
            qualifier_source.count("run_scratch_logged q7-attempt009-failure-replay 0"),
            1,
        )
        scratch_create = qualifier_source.index('/usr/bin/mkdir -m 700 -- "${SCRATCH}"')
        pre_scratch_process_check = qualifier_source.index(
            "verify_no_prohibited_processes_before_scratch\n"
        )
        replay008 = qualifier_source.index(
            "run_scratch_logged q7-attempt008-failure-replay 0"
        )
        replay009 = qualifier_source.index(
            "run_scratch_logged q7-attempt009-failure-replay 0"
        )
        absence_before = qualifier_source.index(
            'FAILED_ATTEMPT009_ABSENCE_BEFORE="$(failed_attempt009_absence_digest)"'
        )
        absence_precheckout = qualifier_source.index(
            'FAILED_ATTEMPT009_ABSENCE_PRECHECKOUT="$(failed_attempt009_absence_digest)"'
        )
        absence_after = qualifier_source.index(
            'FAILED_ATTEMPT009_ABSENCE_AFTER="$(failed_attempt009_absence_digest)"'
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
        self.assertLess(absence_before, scratch_create)
        self.assertLess(scratch_create, replay008)
        self.assertLess(replay008, replay009)
        self.assertLess(replay009, absence_precheckout)
        self.assertLess(absence_precheckout, root_create)
        self.assertLess(root_create, absence_after)
        self.assertIn(
            "Final attempt-010 SCRATCH log inventory differs from the exact "
            "twelve-file contract.",
            qualifier_source,
        )
        self.assertIn(
            "Attempt-010 package inventory differs from the exact sixteen-file "
            "contract.",
            qualifier_source,
        )
        for required in (
            (
                "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
                "canonicalization_failure_closure_v1.json"
            ),
            (
                "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
                "canonicalization_failure_closure.py"
            ),
            'verify_file "${SCRATCH}/logs/q7-attempt009-failure-replay.stdout" 420',
            "324e80a6f4f1e2f2b4160c093c6e961c3691b12112b4b9263f4fee03472a30a9",
            (
                '[[ "${FAILED_ATTEMPT009_ABSENCE_PRECHECKOUT}" == '
                '"${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]]'
            ),
            (
                '[[ "${FAILED_ATTEMPT009_ABSENCE_AFTER}" == '
                '"${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]]'
            ),
        ):
            self.assertIn(required, qualifier_source)

    def test_prior007_validator_accepts_only_authentic_producer_order(self) -> None:
        validator_source = _embedded_prior007_validator_source()
        validator_tree = ast.parse(validator_source, filename="<prior007-validator>")
        validator_node = next(
            node
            for node in validator_tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "validate_prior007_record_bytes"
        )
        exact_source = ast.get_source_segment(validator_source, validator_node)
        if exact_source is None:
            self.fail("could not recover embedded prior007 validator source")
        self.assertIn("parse_float=reject_float", exact_source)
        self.assertIn("parse_constant=reject_constant", exact_source)
        self.assertIn("sort_keys=False", exact_source)
        self.assertIn("allow_nan=False", exact_source)
        self.assertNotIn("sort_keys=True", exact_source)

        validator = _prior007_validator()
        producer_bytes = _prior007_authentic_bytes()
        record = json.loads(producer_bytes)

        def assert_rejected(
            payload: bytes,
            message: str,
            *,
            message_prefix: bool = False,
        ) -> None:
            expected = re.escape(
                "prior attempt-007 post-builder record error: " + message
            )
            if message_prefix:
                expected += ".+"
            with self.assertRaisesRegex(SystemExit, rf"\A{expected}\Z"):
                validator(payload)

        validator(producer_bytes)

        globally_sorted = (
            json.dumps(
                record,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=True,
                allow_nan=False,
            )
            + "\n"
        ).encode("ascii")
        self.assertNotEqual(producer_bytes, globally_sorted)
        self.assertEqual(json.loads(producer_bytes), json.loads(globally_sorted))
        assert_rejected(
            globally_sorted,
            "record is not exact historical producer-ordered compact ASCII JSON "
            "plus LF",
        )

        duplicate_scope = (
            producer_bytes[:-2]
            + b',"scope":'
            + json.dumps(record["scope"]).encode("ascii")
            + b"}\n"
        )
        assert_rejected(duplicate_scope, "duplicate JSON key: scope")
        assert_rejected(
            producer_bytes.replace(b'"bytes":2653', b'"bytes":NaN', 1),
            "non-finite JSON constant is forbidden: NaN",
        )
        assert_rejected(
            producer_bytes.replace(b'"bytes":2653', b'"bytes":1.5', 1),
            "floating-point JSON value is forbidden: 1.5",
        )
        for label, hostile, message, prefix in (
            (
                "crlf",
                producer_bytes[:-1] + b"\r\n",
                (
                    "record is not exact historical producer-ordered compact ASCII "
                    "JSON plus LF"
                ),
                False,
            ),
            (
                "missing-lf",
                producer_bytes[:-1],
                (
                    "record is not exact historical producer-ordered compact ASCII "
                    "JSON plus LF"
                ),
                False,
            ),
            (
                "extra-lf",
                producer_bytes + b"\n",
                (
                    "record is not exact historical producer-ordered compact ASCII "
                    "JSON plus LF"
                ),
                False,
            ),
            (
                "nul",
                producer_bytes[:-1] + b"\x00\n",
                "record is not strict ASCII JSON: ",
                True,
            ),
            (
                "non-ascii",
                producer_bytes[:-1] + b"\x80\n",
                "record is not strict ASCII JSON: ",
                True,
            ),
        ):
            with self.subTest(label=label):
                assert_rejected(hostile, message, message_prefix=prefix)

        semantic_mutations = []
        expected_messages = (
            "top-level key set differs",
            "observation key set differs",
            "scope differs",
            "observation UTC differs",
            "observation scope differs",
            "run-001 claim member ledger differs",
            "run-002 claim absence binding differs",
            "run-002 results absence binding differs",
        )
        for mutation, expected_message in enumerate(expected_messages):
            changed = copy.deepcopy(record)
            if mutation == 0:
                changed["unknown"] = True
            elif mutation == 1:
                del changed["observation"]["run002_claim"]
            elif mutation == 2:
                changed["scope"] = "broadened"
            elif mutation == 3:
                changed["observation"]["observed_date_utc"] = "2026-08-32T00:00:00Z"
            elif mutation == 4:
                changed["observation"]["observation_scope"] = "broadened"
            elif mutation == 5:
                changed["observation"]["run001_claim"]["members"][0]["bytes"] = True
            elif mutation == 6:
                changed["observation"]["run002_claim"]["exists"] = 0
            else:
                changed["observation"]["run002_results_root"]["path"] = "/wrong"
            hostile = (
                json.dumps(
                    changed,
                    sort_keys=False,
                    separators=(",", ":"),
                    ensure_ascii=True,
                    allow_nan=False,
                )
                + "\n"
            ).encode("ascii")
            semantic_mutations.append((mutation, expected_message, hostile))
        for mutation, expected_message, hostile in semantic_mutations:
            with self.subTest(mutation=mutation):
                assert_rejected(hostile, expected_message)

    def test_package_builder_is_exact16_and_binds_every_source(self) -> None:
        expected_names = (
            "m4-run002-q7-qualify-4082134d8c6b-attempt-010-v3.sh",
            "m4-run002-q7-build-4082134d8c6b-v3.py",
            "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
            "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
            "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
            "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
            "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json",
            "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py",
            "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json",
            "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py",
            "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json",
            "verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py",
            (
                "m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_"
                "failure_closure_v1.json"
            ),
            (
                "verify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_"
                "failure_closure.py"
            ),
            (
                "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
                "canonicalization_failure_closure_v1.json"
            ),
            (
                "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
                "canonicalization_failure_closure.py"
            ),
        )
        members = PACKAGE_BUILDER.MEMBERS
        self.assertEqual(len(members), 16)
        self.assertEqual(
            tuple(member.archive_name for member in members), expected_names
        )
        self.assertEqual(len(set(expected_names)), 16)
        self.assertEqual(
            tuple(name for name in expected_names if len(name.encode("ascii")) > 100),
            PACKAGE_BUILDER.EXPECTED_GNU_LONG_NAMES,
        )
        self.assertEqual(
            [
                len(name.encode("ascii"))
                for name in PACKAGE_BUILDER.EXPECTED_GNU_LONG_NAMES
            ],
            [101, 103],
        )
        self.assertEqual(
            PACKAGE_BUILDER.OUTPUT.as_posix(),
            "wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010.tar",
        )
        self.assertFalse((ROOT / PACKAGE_BUILDER.OUTPUT).exists())
        payloads = []
        for member in members:
            source = ROOT / member.source
            payload = source.read_bytes()
            encoded_name = member.archive_name.encode("ascii", errors="strict")
            self.assertTrue(1 <= len(encoded_name) <= 255)
            self.assertEqual(source.name, member.archive_name)
            self.assertNotIn("/", member.archive_name)
            self.assertNotIn("\\", member.archive_name)
            self.assertEqual(len(payload), member.size, member.archive_name)
            self.assertEqual(
                hashlib.sha256(payload).hexdigest(),
                member.sha256,
                member.archive_name,
            )
            payloads.append(
                (member, payload, PACKAGE_BUILDER.source_snapshot(source.lstat()))
            )
        self.assertEqual(
            (members[0].size, members[0].sha256),
            (
                198_025,
                "bcb9549b087d45aca8b00e57e794f69af071031d2735cc68bbd06aaa91425098",
            ),
        )
        self.assertEqual(
            (members[1].size, members[1].sha256),
            (
                113_871,
                "4444380431860378554146b0875a1cef161edc7a17e7a3c16fa354f88a2bfdee",
            ),
        )
        self.assertEqual(
            (members[-2].size, members[-2].sha256),
            (
                14_874,
                "2724b03783661267ccf90df556cc88a2457c8fa3cc44df8db968f80996f04975",
            ),
        )
        self.assertEqual(
            (members[-1].size, members[-1].sha256),
            (
                29_497,
                "6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87",
            ),
        )

        stream = PACKAGE_BUILDER.io.BytesIO()
        with PACKAGE_BUILDER.tarfile.open(
            fileobj=stream,
            mode="w:",
            format=PACKAGE_BUILDER.tarfile.GNU_FORMAT,
        ) as archive:
            for member, payload, _ in payloads:
                header = PACKAGE_BUILDER.tarfile.TarInfo(member.archive_name)
                header.size = member.size
                header.mode = 0o400
                header.uid = 0
                header.gid = 0
                header.uname = ""
                header.gname = ""
                header.mtime = 0
                header.type = PACKAGE_BUILDER.tarfile.REGTYPE
                archive.addfile(header, PACKAGE_BUILDER.io.BytesIO(payload))
        archive_bytes = stream.getvalue()
        self.assertEqual(PACKAGE_BUILDER.EXPECTED_ARCHIVE_BYTES, 624_640)
        self.assertEqual(
            PACKAGE_BUILDER.EXPECTED_ARCHIVE_SHA256,
            "45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff",
        )
        self.assertEqual(
            PACKAGE_BUILDER.expected_gnu_tar_size(payloads),
            624_640,
        )
        self.assertEqual(len(archive_bytes), 624_640)
        self.assertEqual(
            hashlib.sha256(archive_bytes).hexdigest(),
            "45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff",
        )
        self.assertEqual(PACKAGE_BUILDER.render_gnu_archive(payloads), archive_bytes)
        PACKAGE_BUILDER.verify_expected_archive_identity(
            archive_bytes, "prepublication"
        )
        for stage, hostile in (
            ("prepublication", archive_bytes[:-1]),
            ("published", bytes([archive_bytes[0] ^ 1]) + archive_bytes[1:]),
        ):
            with (
                self.subTest(stage=stage),
                self.assertRaisesRegex(
                    SystemExit,
                    rf"\A{re.escape(f'ATTEMPT010_PACKAGE_ERROR: {stage} GNU archive identity differs from the frozen contract')}\Z",
                ),
            ):
                PACKAGE_BUILDER.verify_expected_archive_identity(hostile, stage)
        PACKAGE_BUILDER.audit_raw_gnu_archive(archive_bytes, payloads)

        def assert_raw_rejected(hostile: bytes, message: str) -> None:
            with self.assertRaisesRegex(
                SystemExit,
                rf"\A{re.escape('ATTEMPT010_PACKAGE_ERROR: ' + message)}\Z",
            ):
                PACKAGE_BUILDER.audit_raw_gnu_archive(hostile, payloads)

        first_name = members[0].archive_name
        long_name = members[-2].archive_name
        longlink_offset = archive_bytes.index(b"././@LongLink")
        body_end = sum(
            len(PACKAGE_BUILDER.deterministic_gnu_header(member))
            + PACKAGE_BUILDER.padded_tar_size(len(payload))
            for member, payload, _ in payloads
        )
        hostile = bytearray(archive_bytes)
        hostile[0] ^= 1
        assert_raw_rejected(
            bytes(hostile), f"raw GNU header bytes differ: {first_name}"
        )
        hostile = bytearray(archive_bytes)
        hostile[512] ^= 1
        assert_raw_rejected(
            bytes(hostile), f"raw GNU payload or zero padding differs: {first_name}"
        )
        hostile = bytearray(archive_bytes)
        hostile[512 + members[0].size] = 1
        assert_raw_rejected(
            bytes(hostile), f"raw GNU payload or zero padding differs: {first_name}"
        )
        for label, index in (
            ("longlink-type", longlink_offset + 156),
            ("longlink-name-payload", longlink_offset + 512),
        ):
            hostile = bytearray(archive_bytes)
            hostile[index] ^= 1
            with self.subTest(label=label):
                assert_raw_rejected(
                    bytes(hostile), f"raw GNU header bytes differ: {long_name}"
                )
        hostile = bytearray(archive_bytes)
        hostile[body_end] = 1
        assert_raw_rejected(
            bytes(hostile), "GNU tar end markers or record padding differ"
        )
        assert_raw_rejected(
            archive_bytes + b"\0",
            "GNU tar byte length differs: expected 624640, observed 624641",
        )
        assert_raw_rejected(
            archive_bytes[:-1],
            "GNU tar byte length differs: expected 624640, observed 624639",
        )
        with PACKAGE_BUILDER.tarfile.open(
            fileobj=PACKAGE_BUILDER.io.BytesIO(archive_bytes), mode="r:"
        ) as archive:
            observed = archive.getmembers()
            self.assertEqual(
                tuple(header.name for header in observed),
                expected_names,
            )
            self.assertEqual(len(observed), 16)
            self.assertTrue(all(header.isreg() for header in observed))
            self.assertTrue(all(not header.pax_headers for header in observed))

        for required in (
            "expected_gnu_tar_size",
            "long_name_payload_size",
            "audit_raw_gnu_archive",
            "tarfile.GNUTYPE_LONGNAME",
            "EXPECTED_GNU_LONG_NAMES",
            "EXPECTED_ARCHIVE_BYTES",
            "EXPECTED_ARCHIVE_SHA256",
            'verify_expected_archive_identity(rendered_archive, "prepublication")',
            'verify_expected_archive_identity(output, "published")',
            "render_gnu_archive(payloads)",
            "format=tarfile.GNU_FORMAT",
            "reopened GNU tar logical member count differs",
            "package inventory is not exactly sixteen unique members",
            "os.O_WRONLY | os.O_CREAT | os.O_EXCL",
            "members=16",
        ):
            self.assertIn(required, PACKAGE_BUILDER_SOURCE)
        self.assertNotIn("USTAR", PACKAGE_BUILDER_SOURCE)

    def test_package_builder_rejects_names_before_output_creation(self) -> None:
        original = PACKAGE_BUILDER.MEMBERS
        output = ROOT / PACKAGE_BUILDER.OUTPUT
        self.assertFalse(output.exists())
        first = original[0]
        hostile_names = (
            ("non-ascii", "é", "package member name is not strict ASCII"),
            (
                "too-long",
                "x" * 256,
                "package member name is not a flat 1..255-byte GNU tar name",
            ),
            (
                "nested",
                "nested/name",
                "package member name is not a flat 1..255-byte GNU tar name",
            ),
            (
                "unexpected-longlink",
                "x" * 101,
                "GNU LongLink member-name set or order differs",
            ),
        )
        try:
            for label, archive_name, message in hostile_names:
                hostile = PACKAGE_BUILDER.Member(
                    source=first.source,
                    archive_name=archive_name,
                    size=first.size,
                    sha256=first.sha256,
                )
                PACKAGE_BUILDER.MEMBERS = (hostile, *original[1:])
                with (
                    self.subTest(label=label),
                    self.assertRaisesRegex(
                        SystemExit,
                        rf"\A{re.escape('ATTEMPT010_PACKAGE_ERROR: ' + message)}\Z",
                    ),
                ):
                    PACKAGE_BUILDER.main()
                self.assertFalse(output.exists())
        finally:
            PACKAGE_BUILDER.MEMBERS = original

        expected_sha256 = PACKAGE_BUILDER.EXPECTED_ARCHIVE_SHA256
        try:
            PACKAGE_BUILDER.EXPECTED_ARCHIVE_SHA256 = "0" * 64
            with self.assertRaisesRegex(
                SystemExit,
                (
                    r"\AATTEMPT010_PACKAGE_ERROR: prepublication GNU archive "
                    r"identity differs from the frozen contract\Z"
                ),
            ):
                PACKAGE_BUILDER.main()
            self.assertFalse(output.exists())
        finally:
            PACKAGE_BUILDER.EXPECTED_ARCHIVE_SHA256 = expected_sha256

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
                {"attempt": 10, "series": "q7"},
                governance_commit,
            )
        )
        self.assertEqual(
            evidence_relative,
            "results/m4-run002-q7-preactivation-111111111111-attempt-010",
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

    def test_evidence_inventory_is_exact_for_attempt010(self) -> None:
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
