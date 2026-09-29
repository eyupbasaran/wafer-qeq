from __future__ import annotations

from collections import Counter
from pathlib import Path
import re

from tools.ci_artifact_contract import (
    EXPERIMENT016_FULL_LINUX_EXPLICIT_DESELECTIONS,
)


REPOSITORY = Path(__file__).resolve().parents[1]
WORKFLOW = REPOSITORY / ".github" / "workflows" / "python.yml"
DEPENDABOT = REPOSITORY / ".github" / "dependabot.yml"

PINNED_ACTIONS = {
    "actions/checkout": (
        "11d5960a326750d5838078e36cf38b85af677262",
        "v4.4.0",
    ),
    "actions/setup-python": (
        "a26af69be951a213d495a4c3e4e4022e16d87065",
        "v5.6.0",
    ),
    "actions/upload-artifact": (
        "ea165f8d65b6e75b540449e92b4886f43607fa02",
        "v4.6.2",
    ),
}
EXPECTED_JOB_COUNT = 5
EXPECTED_COUNTS = Counter(
    {
        "actions/checkout": EXPECTED_JOB_COUNT,
        "actions/setup-python": EXPECTED_JOB_COUNT,
        "actions/upload-artifact": EXPECTED_JOB_COUNT,
    }
)
USES_LINE = re.compile(
    r"^\s*uses:\s*([^@\s]+)@([^\s#]+)(?:\s+#\s+(\S+))?\s*$",
    re.MULTILINE,
)


def test_every_ci_action_is_an_allowlisted_full_sha_with_release_comment() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    records = USES_LINE.findall(text)
    assert len(records) == 3 * EXPECTED_JOB_COUNT
    assert Counter(name for name, _, _ in records) == EXPECTED_COUNTS
    for name, revision, release in records:
        assert re.fullmatch(r"[0-9a-f]{40}", revision)
        assert (revision, release) == PINNED_ACTIONS[name]


def test_dependabot_tracks_sha_pinned_github_actions() -> None:
    text = DEPENDABOT.read_text(encoding="utf-8")
    assert 'package-ecosystem: "github-actions"' in text
    assert 'directory: "/"' in text
    assert 'interval: "weekly"' in text


def test_every_ci_job_uses_the_exact_python_and_hash_locked_install() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert text.count('python-version: "3.11.15"') == EXPECTED_JOB_COUNT
    assert 'python-version: "3.11"' not in text
    assert (
        text.count(
            "python -m pip install --require-hashes --only-binary=:all: "
            "-r requirements/linux-py311-build.txt"
        )
        == EXPECTED_JOB_COUNT
    )
    assert (
        text.count(
            "python -m pip install --require-hashes --only-binary=:all: "
            "-r requirements/linux-py311-dev-formal.txt"
        )
        == EXPECTED_JOB_COUNT
    )
    assert (
        text.count("python -m pip install --no-deps --no-build-isolation .")
        == EXPECTED_JOB_COUNT
    )
    assert text.count("requirements/linux-py311-build.txt") == 2 * EXPECTED_JOB_COUNT
    assert (
        text.count("requirements/linux-py311-dev-formal.txt") == 2 * EXPECTED_JOB_COUNT
    )


def test_full_experiment016_linux_gate_has_exact_scope_and_two_deselections() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    start = text.index(
        "      - name: Run exact full Experiment016 non-artifact Linux contract\n"
    )
    end = text.index(
        "      - name: Require exact full Experiment016 Linux node set and zero skips\n",
        start,
    )
    run_block = text[start:end]
    assert '-m "not artifact_required"' in run_block
    assert run_block.count("--deselect=") == 2
    assert len(EXPERIMENT016_FULL_LINUX_EXPLICIT_DESELECTIONS) == 2
    for node in EXPERIMENT016_FULL_LINUX_EXPLICIT_DESELECTIONS:
        assert f"--deselect={node}" in run_block

    expected_files = (
        "tests/test_experiment016_device_program.py",
        "tests/test_experiment016_csl_source.py",
        "tests/test_experiment016_compile_development.py",
        "tests/test_experiment016_compile_audit.py",
        "tests/test_experiment016_compiler_facts_v2.py",
        "tests/test_experiment016_runtime_untimed.py",
        "tests/test_experiment016_runtime_production.py",
        "tests/test_experiment016_observation_supervisor.py",
        "tests/test_experiment016_observe_compile_v2.py",
        "tests/test_experiment016_isolation_handoff_v2.py",
        "tests/test_experiment016_isolation_launcher_linux.py",
    )
    for path in expected_files:
        assert run_block.count(f"          {path}\n") == 1

    validate_end = text.index(
        "      - name: Run the complete source-only suite\n",
        end,
    )
    validate_block = text[end:validate_end]
    assert "--contract experiment016-full-linux" in validate_block
    assert '--junit "${RUNNER_TEMP}/junit-experiment016-full-linux.xml"' in (
        validate_block
    )
