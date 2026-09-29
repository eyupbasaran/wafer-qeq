#!/usr/bin/env python3
"""Offline executable-ledger regression for the Run003 Q v2r1 qualifier."""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
import tarfile
from typing import Any


HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parent / "wafer-qeq-m4"
GATE = REPOSITORY / "experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py"
QUALIFIER = HERE / "run003_q_qualify_v2r2.sh"
PACKAGE = HERE / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r2.tar"
DRIVER = HERE / "run003_q_one_connection_driver_v2r2.materialized.sh"
DRIVER_MATERIALIZER = HERE / "materialize_run003_q_driver_v2r2.py"
QUALIFIER_MEMBER = "payload/scripts/run003_q_qualify_v2r2.sh"
GIT_BASH = Path(r"C:\Program Files\Git\usr\bin\bash.exe")
GIT_BASH_BYTES = 2_553_064
GIT_BASH_SHA256 = "fc362aae1f217d34d02237d99527839dd6cf85b37c7a0277109400bfa0faa594"
GATE_BYTES = 72_424
GATE_SHA256 = "014fd5ab23af633a237107a05dadea884e2862b9cc3624d5515e5d5864560506"
EXPECTED_LEDGER_BYTES = 3_034
EXPECTED_LEDGER_SHA256 = "8933a11f349766209247f0abe4651b23403cdabe7c1acb279aed3e35351f4c25"


class RegressionError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise RegressionError(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def stable(path: Path, *, label: str, expected_nlink: int = 1) -> bytes:
    before = path.lstat()
    if (
        path.is_symlink()
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != expected_nlink
    ):
        fail(f"{label} regular-file/link identity differs: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    fields = (
        "st_dev",
        "st_ino",
        "st_mode",
        "st_nlink",
        "st_size",
        "st_mtime_ns",
        "st_ctime_ns",
    )
    if tuple(getattr(before, field) for field in fields) != tuple(
        getattr(after, field) for field in fields
    ) or len(payload) != before.st_size:
        fail(f"{label} changed while read: {path}")
    return payload


def load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        fail(f"cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def gate_ledgers() -> dict[str, object]:
    payload = stable(GATE, label="sealed G activation gate")
    if len(payload) != GATE_BYTES or sha256(payload) != GATE_SHA256:
        fail("sealed G activation-gate identity differs")
    try:
        tree = ast.parse(payload, filename=str(GATE))
    except SyntaxError as exc:
        raise RegressionError("sealed G activation gate does not parse") from exc
    wanted = {
        "EXPECTED_FOCUSED_MODULES",
        "EXPECTED_FOCUSED_TEST_COUNT",
        "EXPECTED_PROCESS_PATTERN_CLASSES",
        "EXPECTED_PROCESS_PATTERNS",
    }
    assignments: dict[str, object] = {}
    cardinalities = {name: 0 for name in wanted}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or target.id not in wanted:
            continue
        cardinalities[target.id] += 1
        try:
            assignments[target.id] = ast.literal_eval(node.value)
        except (TypeError, ValueError) as exc:
            raise RegressionError(f"sealed G ledger is not literal: {target.id}") from exc
    if cardinalities != {name: 1 for name in wanted} or set(assignments) != wanted:
        fail("sealed G ledger assignment cardinalities differ")

    classes = assignments["EXPECTED_PROCESS_PATTERN_CLASSES"]
    patterns = assignments["EXPECTED_PROCESS_PATTERNS"]
    focused = assignments["EXPECTED_FOCUSED_MODULES"]
    focused_count = assignments["EXPECTED_FOCUSED_TEST_COUNT"]
    if (
        type(classes) is not tuple
        or len(classes) != 12
        or any(type(value) is not str for value in classes)
        or type(patterns) is not tuple
        or len(patterns) != 12
        or any(
            type(entry) is not dict
            or set(entry) != {"class", "pattern"}
            or type(entry["class"]) is not str
            or type(entry["pattern"]) is not str
            for entry in patterns
        )
        or tuple(entry["class"] for entry in patterns) != classes
        or type(focused) is not tuple
        or len(focused) != 30
        or any(type(value) is not str for value in focused)
        or focused_count != 667
    ):
        fail("sealed G executable-ledger structure differs")
    result: dict[str, object] = {
        "focused_test_count": focused_count,
        "focused_tests": list(focused),
        "process_classes": list(classes),
        "process_patterns": list(patterns),
    }
    serialized = canonical(result)
    if (
        len(serialized) != EXPECTED_LEDGER_BYTES
        or sha256(serialized) != EXPECTED_LEDGER_SHA256
    ):
        fail("sealed G combined executable-ledger identity differs")
    return result


def extract_array_block(text: str, name: str) -> str:
    header = f"readonly -a {name}=("
    lines = text.splitlines()
    starts = [index for index, line in enumerate(lines) if line == header]
    if len(starts) != 1:
        fail(f"qualifier {name} declaration cardinality differs")
    start = starts[0]
    ends = [index for index in range(start + 1, len(lines)) if lines[index] == ")"]
    if not ends:
        fail(f"qualifier {name} declaration is unterminated")
    end = ends[0]
    interior = lines[start + 1 : end]
    if not interior:
        fail(f"qualifier {name} declaration is empty")
    if name == "PROCESS_PATTERNS":
        allowed = re.compile(r"  '[^'\r\n]+'").fullmatch
    else:
        allowed = re.compile(r"  [A-Za-z0-9_./-]+(?: [A-Za-z0-9_./-]+)*").fullmatch
    if any(allowed(line) is None for line in interior):
        fail(f"qualifier {name} declaration escaped the inert extraction grammar")
    return "\n".join(lines[start : end + 1])


def run_bash(script: str, *, label: str) -> bytes:
    bash = stable(GIT_BASH, label="pinned Git Bash")
    if len(bash) != GIT_BASH_BYTES or sha256(bash) != GIT_BASH_SHA256:
        fail("Git Bash identity differs")
    environment = {
        "HOME": str(HERE / "nonexistent-home"),
        "PATH": (
            r"C:\Windows\System32;C:\Program Files\Git\bin;"
            r"C:\Program Files\Git\usr\bin"
        ),
        "LC_ALL": "C",
        "LANG": "C",
        "TZ": "UTC",
    }
    try:
        result = subprocess.run(
            [str(GIT_BASH), "--noprofile", "--norc", "-c", script],
            cwd=HERE,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            shell=False,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RegressionError(f"offline Git Bash {label} failed to run") from exc
    if result.returncode != 0 or result.stderr:
        fail(
            f"offline Git Bash {label} failed ({result.returncode}): "
            + result.stderr.decode("utf-8", errors="replace")[:500]
        )
    return result.stdout


def shell_expanded_ledgers(qualifier_payload: bytes) -> dict[str, list[str]]:
    if b"\r" in qualifier_payload or not qualifier_payload.endswith(b"\n"):
        fail("qualifier newline contract differs")
    try:
        text = qualifier_payload.decode("ascii")
    except UnicodeDecodeError as exc:
        raise RegressionError("qualifier is not ASCII") from exc
    blocks = [
        extract_array_block(text, "PROCESS_CLASSES"),
        extract_array_block(text, "PROCESS_PATTERNS"),
        extract_array_block(text, "FOCUSED_TESTS"),
    ]
    script = "\n".join(
        [
            "set -euo pipefail",
            *blocks,
            "emit_array() {",
            "  local label=\"$1\"; shift",
            "  printf '%s\\0%s\\0' \"${label}\" \"$#\"",
            "  (( $# == 0 )) || printf '%s\\0' \"$@\"",
            "}",
            'emit_array PROCESS_CLASSES "${PROCESS_CLASSES[@]}"',
            'emit_array PROCESS_PATTERNS "${PROCESS_PATTERNS[@]}"',
            'emit_array FOCUSED_TESTS "${FOCUSED_TESTS[@]}"',
            "",
        ]
    )
    output = run_bash(script, label="array expansion")
    fields = output.split(b"\0")
    if not fields or fields[-1] != b"":
        fail("Git Bash array expansion framing differs")
    fields.pop()
    result: dict[str, list[str]] = {}
    cursor = 0
    for expected_label in ("PROCESS_CLASSES", "PROCESS_PATTERNS", "FOCUSED_TESTS"):
        if cursor + 2 > len(fields):
            fail("Git Bash array expansion is truncated")
        try:
            label = fields[cursor].decode("ascii")
            count_text = fields[cursor + 1].decode("ascii")
        except UnicodeDecodeError as exc:
            raise RegressionError("Git Bash array expansion is not ASCII") from exc
        cursor += 2
        if label != expected_label or re.fullmatch(r"[1-9][0-9]*", count_text) is None:
            fail("Git Bash array expansion label/count differs")
        count = int(count_text)
        if cursor + count > len(fields):
            fail("Git Bash array expansion member count exceeds framing")
        try:
            values = [field.decode("ascii") for field in fields[cursor : cursor + count]]
        except UnicodeDecodeError as exc:
            raise RegressionError("Git Bash array member is not ASCII") from exc
        cursor += count
        result[expected_label] = values
    if cursor != len(fields):
        fail("Git Bash array expansion has trailing fields")
    return result


def focused_result_count(qualifier_payload: bytes) -> tuple[int, bytes]:
    marker = b'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":'
    matches = re.findall(re.escape(marker) + rb"([1-9][0-9]*)}", qualifier_payload)
    if len(matches) != 1:
        fail("qualifier focused-result count cardinality differs")
    count = int(matches[0])
    fragment = (
        b'[[ "$(tail -n 1 -- "${LOGS}/junit-verify.stdout")" == \\\n'
        + b"  'RESULT_JSON={\"errors\":0,\"failures\":0,\"skipped\":0,\"tests\":"
        + str(count).encode("ascii")
        + b"}' ]] \\\n  || die 'focused JUnit is not exactly "
        + str(count).encode("ascii")
        + b"/"
        + str(count).encode("ascii")
        + b" all-pass'"
    )
    if qualifier_payload.count(fragment) != 1:
        fail("qualifier focused-result consumer differs")
    return count, fragment


def exact_compare(
    observed: dict[str, list[str]],
    expected: dict[str, object],
    focused_test_count: int,
) -> None:
    classes = observed.get("PROCESS_CLASSES")
    patterns = observed.get("PROCESS_PATTERNS")
    focused = observed.get("FOCUSED_TESTS")
    expected_entries = expected["process_patterns"]
    if not isinstance(expected_entries, list):
        fail("internal sealed G process-pattern ledger differs")
    if classes != expected["process_classes"]:
        fail("actual Bash-expanded PROCESS_CLASSES differ from sealed G")
    if patterns != [entry["pattern"] for entry in expected_entries]:
        fail("actual Bash-expanded PROCESS_PATTERNS differ from sealed G")
    if focused != expected["focused_tests"]:
        fail("actual Bash-expanded FOCUSED_TESTS differ from sealed G")
    if focused_test_count != expected["focused_test_count"]:
        fail("qualifier focused-result test count differs from sealed G")
    if len(classes) != 12 or len(patterns) != 12 or len(focused) != 30:
        fail("actual Bash-expanded executable-ledger cardinalities differ")
    if [entry["class"] for entry in expected_entries] != classes:
        fail("sealed G process class/pattern alignment differs")


def structural_consumption(qualifier_payload: bytes) -> None:
    text = qualifier_payload.decode("ascii")
    required = (
        'for index in "${!PROCESS_PATTERNS[@]}"; do',
        'if [[ "${args}" =~ ${PROCESS_PATTERNS[index]} ]]; then',
        'relevant+=("${PROCESS_CLASSES[index]}|${line}")',
        'for relative in "${FOCUSED_TESTS[@]}"; do pytest_argv+=("${REPO}/${relative}"); done',
    )
    positions: list[int] = []
    for fragment in required:
        if text.count(fragment) != 1:
            fail(f"qualifier executable-ledger consumer cardinality differs: {fragment}")
        positions.append(text.index(fragment))
    if not (positions[0] < positions[1] < positions[2] < positions[3]):
        fail("qualifier executable-ledger consumer order differs")


def negative_regression(
    qualifier_payload: bytes,
    observed: dict[str, list[str]],
    expected: dict[str, object],
    focused_test_count: int,
    focused_fragment: bytes,
) -> list[str]:
    classes = list(observed["PROCESS_CLASSES"])
    patterns = list(observed["PROCESS_PATTERNS"])
    focused = list(observed["FOCUSED_TESTS"])
    rejected: list[str] = []

    def require_rejected(
        label: str,
        candidate_classes: list[str],
        candidate_patterns: list[str],
        candidate_focused: list[str],
        candidate_focused_test_count: int = focused_test_count,
    ) -> None:
        candidate = {
            "PROCESS_CLASSES": candidate_classes,
            "PROCESS_PATTERNS": candidate_patterns,
            "FOCUSED_TESTS": candidate_focused,
        }
        try:
            exact_compare(candidate, expected, candidate_focused_test_count)
        except RegressionError:
            rejected.append(label)
        else:
            fail(f"executable-ledger mutation was accepted: {label}")

    old_escaped = list(patterns)
    for index in range(6):
        separator = old_escaped[index].rfind(".")
        if separator < 0:
            fail(f"sealed G filename pattern lacks separator: {index}")
        mutated = list(patterns)
        mutated[index] = mutated[index][:separator] + "[.]" + mutated[index][separator + 1 :]
        require_rejected(f"old-escaped-pattern-{index}", classes, mutated, focused)
        old_escaped[index] = mutated[index]
    require_rejected("aggregate-frozen-v2-patterns", classes, old_escaped, focused)

    reordered_classes = list(classes)
    reordered_patterns = list(patterns)
    reordered_classes[0], reordered_classes[1] = reordered_classes[1], reordered_classes[0]
    reordered_patterns[0], reordered_patterns[1] = reordered_patterns[1], reordered_patterns[0]
    require_rejected("process-reordered", reordered_classes, reordered_patterns, focused)
    require_rejected("process-missing", classes[:-1], patterns[:-1], focused)
    require_rejected("process-extra", [*classes, "extra"], [*patterns, "extra"], focused)
    duplicate_classes = list(classes)
    duplicate_patterns = list(patterns)
    duplicate_classes[-1], duplicate_patterns[-1] = classes[0], patterns[0]
    require_rejected("process-duplicate", duplicate_classes, duplicate_patterns, focused)
    misaligned_patterns = list(patterns)
    misaligned_patterns[0], misaligned_patterns[1] = misaligned_patterns[1], misaligned_patterns[0]
    require_rejected("class-pattern-misaligned", classes, misaligned_patterns, focused)
    mutated_classes = list(classes)
    mutated_classes[0] += "-mutated"
    require_rejected("process-class-mutated", mutated_classes, patterns, focused)

    reordered_focused = list(focused)
    reordered_focused[0], reordered_focused[1] = reordered_focused[1], reordered_focused[0]
    require_rejected("focused-reordered", classes, patterns, reordered_focused)
    require_rejected("focused-missing", classes, patterns, focused[:-1])
    require_rejected("focused-extra", classes, patterns, [*focused, "tests/extra.py"])
    duplicate_focused = list(focused)
    duplicate_focused[-1] = focused[0]
    require_rejected("focused-duplicate", classes, patterns, duplicate_focused)
    mutated_fragment = focused_fragment.replace(b"667", b"666")
    if mutated_fragment == focused_fragment or qualifier_payload.count(focused_fragment) != 1:
        fail("focused-result mutation setup differs")
    mutated_qualifier = qualifier_payload.replace(focused_fragment, mutated_fragment, 1)
    mutated_count, _ = focused_result_count(mutated_qualifier)
    require_rejected(
        "focused-result-count-mutated",
        classes,
        patterns,
        focused,
        mutated_count,
    )
    return sorted(rejected)


def conservative_widening_witnesses(expected: dict[str, object]) -> None:
    entries = expected["process_patterns"]
    if not isinstance(entries, list):
        fail("internal process-pattern ledger differs")
    patterns = [entry["pattern"] for entry in entries[:6]]
    old_patterns: list[str] = []
    canonical_names: list[str] = []
    widened_names: list[str] = []
    for pattern in patterns:
        separator = pattern.rfind(".")
        if separator < 0:
            fail("sealed G filename pattern lacks a suffix separator")
        old_pattern = pattern[:separator] + "[.]" + pattern[separator + 1 :]
        if old_pattern.count("[.]") != 1 or old_pattern.replace("[.]", ".", 1) != pattern:
            fail("filename-pattern correction is not the exact escaped-dot widening")
        old_patterns.append(old_pattern)
        canonical_names.append(pattern)
        widened_names.append(pattern[:separator] + "X" + pattern[separator + 1 :])

    def array(name: str, values: list[str]) -> str:
        return f"{name}=(" + " ".join(shlex.quote(value) for value in values) + ")"

    script = "\n".join(
        [
            "set -euo pipefail",
            array("new_patterns", patterns),
            array("old_patterns", old_patterns),
            array("canonical_names", canonical_names),
            array("widened_names", widened_names),
            'for index in "${!new_patterns[@]}"; do',
            '  [[ "${canonical_names[index]}" =~ ${new_patterns[index]} ]] || exit 51',
            '  [[ "${canonical_names[index]}" =~ ${old_patterns[index]} ]] || exit 52',
            '  [[ "${widened_names[index]}" =~ ${new_patterns[index]} ]] || exit 53',
            '  [[ ! "${widened_names[index]}" =~ ${old_patterns[index]} ]] || exit 54',
            "done",
            "printf '%s\\n' conservative-widening-witness-pass",
            "",
        ]
    )
    if (
        run_bash(script, label="conservative-widening witnesses")
        != b"conservative-widening-witness-pass\n"
    ):
        fail("Git Bash conservative-widening witness output differs")


def ledger_regression(qualifier_payload: bytes) -> dict[str, object]:
    expected = gate_ledgers()
    observed = shell_expanded_ledgers(qualifier_payload)
    focused_test_count, focused_fragment = focused_result_count(qualifier_payload)
    structural_consumption(qualifier_payload)
    exact_compare(observed, expected, focused_test_count)
    rejected = negative_regression(
        qualifier_payload,
        observed,
        expected,
        focused_test_count,
        focused_fragment,
    )
    conservative_widening_witnesses(expected)
    actual = {
        "focused_test_count": focused_test_count,
        "focused_tests": observed["FOCUSED_TESTS"],
        "process_classes": observed["PROCESS_CLASSES"],
        "process_patterns": [
            {"class": class_name, "pattern": pattern}
            for class_name, pattern in zip(
                observed["PROCESS_CLASSES"], observed["PROCESS_PATTERNS"], strict=True
            )
        ],
    }
    serialized = canonical(actual)
    if (
        len(serialized) != EXPECTED_LEDGER_BYTES
        or sha256(serialized) != EXPECTED_LEDGER_SHA256
    ):
        fail("actual Bash-expanded combined ledger identity differs")
    return {
        "actual_bash_expansion": "exact-three-declaration-blocks-expanded-by-pinned-git-bash",
        "combined_ledger": {
            "bytes": len(serialized),
            "sha256": sha256(serialized),
        },
        "conservative_widening": (
            "six-exact-syntactic-escaped-dot-to-dot-relations-with-bash-witnesses"
        ),
        "focused_module_count": len(observed["FOCUSED_TESTS"]),
        "focused_test_result_count": focused_test_count,
        "negative_classes_rejected": rejected,
        "negative_count": len(rejected),
        "process_pattern_count": len(observed["PROCESS_PATTERNS"]),
        "status": "exact-ordered-executable-ledger-parity-passed",
    }


def package_member(package_payload: bytes, name: str) -> bytes:
    try:
        archive = tarfile.open(fileobj=io.BytesIO(package_payload), mode="r:")
    except (OSError, tarfile.TarError) as exc:
        raise RegressionError("sealed qualification package is unreadable") from exc
    with archive:
        members = archive.getmembers()
        if len({member.name for member in members}) != len(members):
            fail("sealed package contains duplicate member names")
        matches = [member for member in members if member.name == name]
        if len(matches) != 1 or not matches[0].isreg():
            fail(f"sealed package member cardinality/type differs: {name}")
        stream = archive.extractfile(matches[0])
        if stream is None:
            fail(f"cannot read sealed package member: {name}")
        return stream.read()


def sealed_regression() -> dict[str, object]:
    materializer = load("_v2r1_shell_ledger_driver_materializer", DRIVER_MATERIALIZER)
    driver = stable(DRIVER, label="materialized v2r1 driver")
    package = stable(PACKAGE, label="sealed v2r1 package")
    recovered = materializer.recover(driver)
    if recovered != package:
        fail("whole-driver recovered package differs from sealed v2r1 package")
    qualifier_payload = package_member(package, QUALIFIER_MEMBER)
    if qualifier_payload != stable(QUALIFIER, label="local v2r1 qualifier"):
        fail("whole-driver packaged qualifier differs from local v2r1 source")
    return {
        "driver": {"bytes": len(driver), "sha256": sha256(driver)},
        "embedded_package": {"bytes": len(recovered), "sha256": sha256(recovered)},
        "package": {"bytes": len(package), "sha256": sha256(package)},
        "qualifier": {"bytes": len(qualifier_payload), "sha256": sha256(qualifier_payload)},
        "regression": ledger_regression(qualifier_payload),
        "status": "whole-driver-package-executable-ledger-parity-passed",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("Source", "Sealed"), default="Source")
    args = parser.parse_args()
    qualifier = stable(QUALIFIER, label="v2r1 qualifier source")
    result: dict[str, object] = {
        "network_used": False,
        "phase": args.phase,
        "source_regression": ledger_regression(qualifier),
        "status": "offline-shell-ledger-source-regression-passed",
    }
    if args.phase == "Sealed":
        result["sealed_regression"] = sealed_regression()
        result["status"] = "offline-shell-ledger-sealed-regression-passed"
    print(canonical(result).decode("ascii"), end="")


if __name__ == "__main__":
    try:
        main()
    except RegressionError as exc:
        raise SystemExit(f"RUN003_Q_SHELL_LEDGER_REGRESSION_ERROR: {exc}") from exc
