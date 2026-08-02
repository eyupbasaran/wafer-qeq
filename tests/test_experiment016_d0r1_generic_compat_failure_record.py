from __future__ import annotations

import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RECORD_PATH = (
    ROOT / "provenance/d0r1/exp016-d0r1-generic-compat-run-001-failure-record-v1.json"
)
DISCLOSURE_PATH = (
    ROOT / "experiments/016_generic_csl_backend/"
    "D0R1_GENERIC_COMPAT_RUN_001_FAILURE_DISCLOSURE_2026-07-30.md"
)

TAG = "private-d0r1-exp016-compat-source-v1"
TAG_OBJECT = "98340d42f7f4d8d04018ae45bf3362565afc33ce"
COMMIT_A = "1508dfc85b8fe4ec5a3203cb4e04d445fa5fdf88"
TREE_A = "e85fd8e3a404ae55cc381b2cc4882b4add015a4f"
RECEIPT_SHA256 = "52b8f8f7ded680c47611390b36f3c9d4acb5e66d8a2af79c14b15fbcaab20946"


def _git(*arguments: str) -> str:
    result = subprocess.run(
        ["git", *arguments],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stderr == ""
    return result.stdout.strip()


def test_failure_record_is_canonical_and_closed() -> None:
    raw = RECORD_PATH.read_bytes()
    record = json.loads(raw)
    assert raw == (
        json.dumps(
            record,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
        + b"\n"
    )
    assert set(record) == {
        "authority",
        "diagnosis",
        "disposition",
        "evidence",
        "result",
        "schema",
        "source_custody",
        "version",
    }
    assert record["schema"] == ("waferqeq.exp016.d0r1-generic-compat-failure-record.v1")
    assert record["version"] == 1
    assert set(record["authority"].values()) == {False}
    assert record["result"] == {
        "compiler_invocations": 0,
        "last_completed_stage": "lock-release-complete",
        "lock_acquired": True,
        "lock_released": True,
        "monitor_anomalies": [],
        "monitor_complete": True,
        "outcome": "generic-toolchain-syntax-not-established",
        "reason_codes": ["sdk-entry-writable-by-others"],
        "runtime_launches": 0,
        "simulator_launches": 0,
        "status": "closed-failed-host-custody-before-tool-invocation",
        "version_probe_invocations": 0,
        "wse_launches": 0,
    }
    assert record["disposition"]["d0r1_attempt_consumed"] is True
    assert record["disposition"]["d0r1_rerun_permitted"] is False
    assert record["disposition"]["d0r1_target_compile_authorized"] is False
    assert record["evidence"]["receipt"]["sha256"] == RECEIPT_SHA256
    assert record["diagnosis"]["verifier_defect"]["accepted"] is False


def test_failure_record_binds_the_immutable_d0r1_tag() -> None:
    record = json.loads(RECORD_PATH.read_bytes())
    assert record["source_custody"] == {
        "commit_a": COMMIT_A,
        "compatibility_tag": TAG,
        "compatibility_tag_object": TAG_OBJECT,
        "tree_a": TREE_A,
    }
    assert _git("rev-parse", f"refs/tags/{TAG}") == TAG_OBJECT
    assert _git("rev-list", "-n", "1", TAG) == COMMIT_A
    assert _git("show", "-s", "--format=%T", COMMIT_A) == TREE_A


def test_disclosure_forbids_scientific_or_target_inference() -> None:
    text = DISCLOSURE_PATH.read_text(encoding="utf-8")
    normalized = " ".join(text.split())
    for required in (
        RECEIPT_SHA256,
        "zero version-probe invocations",
        "zero compiler invocations",
        "must not be deleted,",
        "No D0R1 file, ref, receipt, or claim may be rewritten",
        "no post hoc patch may qualify D0R1",
        "Target compiler-observation integration remains deferred",
    ):
        assert required in normalized
