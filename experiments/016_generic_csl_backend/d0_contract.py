"""Pure contract for Experiment016 D0 compiler-observation receipts.

D0 authorizes exactly one nonpromotable compiler observation.  It does not
authorize materialization, a runtime or simulator launch, timing, performance,
chemistry, production, or WSE claims.  This module is deliberately limited to
pure parsing and validation: importing it performs no filesystem, process,
network, SDK, simulator, Git, or clock operation.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import PurePosixPath
from typing import Final

RECEIPT_SCHEMA: Final = "waferqeq.experiment016.d0-compiler-observation-receipt.v1"
RECEIPT_VERSION: Final = 1
PASS_STATUS: Final = "compiler-observation-recorded"
FAIL_STATUS: Final = "compiler-observation-failed"
OBSERVATION_CLASS: Final = "nonpromotable-compiler-observation"
NEXT_GATE: Final = "F0 compiler-fact/output-schema freeze"

EVIDENCE_ROOT: Final = PurePosixPath("/home/ubuntu/wafer-qeq-evidence/exp016-d0")
RUN_NAME: Final = "run-001"
CAMPAIGN_ROOT: Final = EVIDENCE_ROOT / RUN_NAME
SHARED_LOCK_PATH: Final = PurePosixPath(
    "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
)
RECEIPT_NAME: Final = "exp016-d0-receipt.json"
RECEIPT_SIDECAR_NAME: Final = "exp016-d0-receipt.sha256"
ATTEMPT_CLAIM_NAME: Final = "attempt.claim"
ATTEMPT_CLAIM_PAYLOAD: Final = f"waferqeq-exp016-d0-attempt-v1 {RUN_NAME}\n".encode(
    "ascii"
)

EXPECTED_SOURCE_TAG: Final = "private-d0-exp016-source-v3"
EXPECTED_QUALIFICATION_TAG: Final = "private-d0-exp016-qualified-v3"
EXPECTED_HEAD_TAGS: Final = [EXPECTED_QUALIFICATION_TAG, EXPECTED_SOURCE_TAG]
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
SOURCE_MANIFEST_PATH: Final = "provenance/d0/exp016-d0-source-manifest-v3.jsonl"
FROZEN_CONTRACT_PATH: Final = (
    "provenance/d0/exp016-d0-compiler-observation-contract-v3.json"
)
SOURCE_QUALIFICATION_CONTROL_PATHS: Final = {
    "contract": FROZEN_CONTRACT_PATH,
    "pretag_workflow": ".github/workflows/exp016-d0-source-v3-pretag.yml",
    "protocol": (
        "experiments/016_generic_csl_backend/"
        "D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
    ),
    "source_manifest": SOURCE_MANIFEST_PATH,
    "workflow": ".github/workflows/exp016-d0-source-v3.yml",
}

PARENT_G1S_TAG: Final = "private-g1-exp016-source-v4"
PARENT_G1S_TAG_OBJECT: Final = "1954d4da2979b12153c5404548ad7753a5a7e402"
PARENT_G1S_COMMIT: Final = "6690c1571445c067ae705d8c18ea8cb67495e21b"
PARENT_G1S_TREE: Final = "3fabe660644a0c54d6e4ff2752fbf107105d2e6d"
PARENT_G1S_RECEIPT_SHA256: Final = (
    "61fdb817e14f67db893fd770fed746d5b4acfad599efebc8fac2e132bc34ca95"
)
PARENT_G1S_OUTER_SHA256: Final = (
    "6bcaeb1a8038b2a095bfdfc6e22f16cbb581de4762033be9af7bc71757e01cd3"
)
PARENT_G1S_MANIFEST_PATH: Final = "provenance/g1/exp016-g1-source-manifest-v4.jsonl"
PARENT_G1S_MANIFEST_SHA256: Final = (
    "d0c00d3e360b136e5264a93e111b6e1f744a90307807cd574e082447f1df86d9"
)
PARENT_G1S_MANIFEST_RECORDS_SHA256: Final = (
    "d34ecb0f5fdd47f44696544a0531a2fc5f539c93a045da6c63f74843e3aa04ca"
)
PARENT_G1S_MANIFEST_SIZE_BYTES: Final = 39_039
FINAL_G1S_RUN_ID: Final = 30_456_969_885
FINAL_G1S_RUN_ATTEMPT: Final = 1
FINAL_G1S_JOB_ID: Final = 90_592_929_906
FINAL_G1S_ARTIFACT_ID: Final = 8_725_953_882
FINAL_G1S_ARTIFACT_NAME: Final = (
    "exp016-g1-source-v4-6690c1571445c067ae705d8c18ea8cb67495e21b-30456969885-1"
)
FINAL_G1S_ARTIFACT_DIGEST: Final = (
    "sha256:75b8ac663c29c796586cd22a2c22114f1dd2686163faf8a6089ff1bfe37a63e7"
)
FINAL_G1S_ARTIFACT_SIZE_BYTES: Final = 113_666
FINAL_G1S_RECEIPT_SHA256: Final = (
    "af2263b963cca20e61b94a1ce9abbc5254c40fd9aaf18476c9e379797b0de60f"
)
FINAL_G1S_JUNIT_SHA256: Final = (
    "c4979758c3e6ca86413ab719779d6ec9fbab84ebf3f88ba4cdd9490c24ee3d40"
)
FINAL_G1S_STDOUT_SHA256: Final = (
    "458c39b80a601ea99145510530e1e081c4f491328ab815cfc60a642a9912e91b"
)
FINAL_G1S_STDERR_SHA256: Final = (
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
)
FINAL_G1S_OUTER_SHA256: Final = (
    "55f1eccf92ae2c557153ba2dfef250813804afa242c716bfb19d99e43361e54b"
)

G1L_RECEIPT_PATH: Final = PurePosixPath(
    "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001/exp016-g1l-receipt.json"
)
G1L_SIDECAR_PATH: Final = G1L_RECEIPT_PATH.with_name("exp016-g1l-receipt.sha256")
G1L_CLAIM_PATH: Final = G1L_RECEIPT_PATH.with_name("attempt.claim")
G1L_RECEIPT_SHA256: Final = (
    "1afd36e4d288c6c00aaf655ee317ba7961f31cedd4418544f899e273855dfdc9"
)
G1L_SIDECAR_SHA256: Final = (
    "1da73635d8f10e07abcca6725f5d7f755c2a01cb29a09033ada68db8b207aba8"
)
G1L_CLAIM_SHA256: Final = (
    "3758259dfe2c8204d151ba2bb69b594131e753266c6f79a5caca3e0e31a22da6"
)
G1L_LIVE_VERIFICATION_SHA256: Final = (
    "e54f632b5573a64247c8fdba9bb691ba7f6a1d902142a1eddd10ff39b2cd09ae"
)
G1L_AUTHORITY_FALSE: Final = {
    "compile_promotion": False,
    "compiler_observation": False,
    "performance_claim": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "wse_launch": False,
}
G1L_LIVE_VERIFICATION_RESULT: Final = {
    "advances_to_d0": True,
    "authorization": G1L_AUTHORITY_FALSE,
    "g1l_qualified": True,
    "receipt_sha256": G1L_RECEIPT_SHA256,
    "receipt_status": "qualified-candidate",
    "schema": ("waferqeq.experiment016.g1l-independent-receipt-verification.v1"),
    "status": "verified-qualified",
    "version": 1,
}

EXPECTED_HOST: Final = {
    "architecture": "x86_64",
    "hostname": "ip-172-31-47-234",
    "os_id": "ubuntu",
    "os_release_sha256": (
        "01af466feb100306498c86aa6bad1815e33036019aa34d4362c20f374ea5c829"
    ),
    "os_version_id": "24.04",
    "python": "CPython 3.12.3",
    "python_executable": "/usr/bin/python3.12",
    "uid": 1000,
}

SDK_DIRECTORY: Final = PurePosixPath("/home/ubuntu/software/cerebras/sdk/cs_sdk")
SDK_SIF_PATH: Final = SDK_DIRECTORY / (
    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
)
CSLC_PATH: Final = SDK_DIRECTORY / "cslc"
CS_PYTHON_PATH: Final = SDK_DIRECTORY / "cs_python"
SDK_DEBUG_SHELL_PATH: Final = SDK_DIRECTORY / "sdk_debug_shell"
APPTAINER_PATH: Final = PurePosixPath("/usr/bin/apptainer")
VERSION_PROBE_INTERPRETER_PATH: Final = PurePosixPath("/usr/bin/dash")
IN_SIF_CSLC_DRIVER_PATH: Final = PurePosixPath(
    "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver"
)
IN_SIF_PYTHON_PATH: Final = PurePosixPath("/python/python-x86_64/bin/python")
IN_SIF_PYTHON_RESOLVED_PATH: Final = PurePosixPath(
    "/cb/toolchains/buildroot/buildroot-all/main/202601080020-115-9c2a6e07/"
    "monolith/rootfs-x86_64/usr/bin/python3.11"
)

AUTHORITY: Final = {
    "chemistry_claim": False,
    "compile_promotion": False,
    "compiler_observation": True,
    "cycle_claim": False,
    "execution": False,
    "independent_scientific_result": False,
    "materialization": False,
    "performance_claim": False,
    "production_claim": False,
    "runtime_launch": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "trusted_compile": False,
    "wse_launch": False,
}

CONTROL_BINDINGS: Final = {
    "contract": {
        "path": FROZEN_CONTRACT_PATH,
        "mode_octal": "0644",
        "sha256": None,
        "size_bytes": None,
    },
    "receipt_contract_module": {
        "path": "experiments/016_generic_csl_backend/d0_contract.py",
        "mode_octal": "0644",
        "sha256": None,
        "size_bytes": None,
    },
    "runner": {
        "path": "tools/run_exp016_d0_compiler_observation.py",
        "mode_octal": "0644",
        "sha256": None,
        "size_bytes": None,
    },
    "verifier": {
        "path": "tools/verify_exp016_d0_compiler_observation_receipt.py",
        "mode_octal": "0644",
        "sha256": None,
        "size_bytes": None,
    },
    "worker": {
        "path": "experiments/016_generic_csl_backend/compile_development.py",
        "mode_octal": "0644",
        "sha256": ("b7361ed23662aefc8e7937decb84a6fc5ddad4d8439b00dae4665fc27d3b280b"),
        "size_bytes": 57_520,
    },
    "importer": {
        "path": "experiments/016_generic_csl_backend/observe_compile_v2.py",
        "mode_octal": "0644",
        "sha256": ("67d18ad608fe508292bf29ed1ebfd069edba101fe3b8ec5b8d84d6c5169caed1"),
        "size_bytes": 73_034,
    },
    "parser": {
        "path": "experiments/016_generic_csl_backend/compiler_facts_v2.py",
        "mode_octal": "0644",
        "sha256": ("c8af884a1f98ea6948228a7b137f789ae8a1e14eb33e253400f9a5967c1fade0"),
        "size_bytes": 70_113,
    },
    "source_manifest_builder": {
        "path": "tools/build_exp016_g1_source_manifest.py",
        "mode_octal": "0644",
        "sha256": ("95f6351f34ee305d29d733a9dc1277d89191dd561bbf7f62ccc55acbd6a6f67c"),
        "size_bytes": 14_914,
    },
    "version_probe": {
        "path": "tools/exp016_cslc_version_probe_v1",
        "mode_octal": "0755",
        "sha256": ("2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"),
        "size_bytes": 456,
    },
    "g1l_contract": {
        "path": "experiments/016_generic_csl_backend/g1l_contract.py",
        "mode_octal": "0644",
        "sha256": ("77d83ad74778b3628c103fe8f2a370ff28033cc53950ee209cc1bb5d26bcb9b8"),
        "size_bytes": 54_647,
    },
    "g1l_collector": {
        "path": "tools/run_exp016_g1l_host_qualification.py",
        "mode_octal": "0644",
        "sha256": ("b60974a28e00df84b4a9a8089067a26055e7f04010ee6a71aba861fc7a531d22"),
        "size_bytes": 102_635,
    },
    "g1l_verifier": {
        "path": "tools/verify_exp016_g1l_host_qualification_receipt.py",
        "mode_octal": "0644",
        "sha256": ("83c277dd628a3547b0eb0e2bafd833fece9b9f043f4a30af77725966807b9121"),
        "size_bytes": 93_813,
    },
    "g1l_frozen_contract": {
        "path": "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json",
        "mode_octal": "0644",
        "sha256": ("ec8d56f9ac989e5267ce7a3032edd127b4276517f367a36bd4ccfbac476ca5ea"),
        "size_bytes": 19_185,
    },
}

WORKER_RECEIPT_SCHEMA: Final = "waferqeq.experiment016.development-compile-receipt"
WORKER_RECEIPT_VERSION: Final = 3
IMPORTER_SCHEMA: Final = "waferqeq.experiment016.compile-observation.v2"
IMPORTER_VERSION: Final = 2
WORKER_TRUST: Final = {
    "classification": "development-only-compiler-untrusted",
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "simulator_launch_authorized": False,
    "wse_launch_authorized": False,
}
IMPORTER_AUTHORITY: Final = {
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "production_claim_eligible": False,
    "simulator_launch_authorized": False,
    "timing_eligible": False,
    "wse_launch_authorized": False,
}
COMPILE_ARGV: Final = [
    "cslc",
    "./layout.csl",
    "--arch=wse3",
    "--fabric-dims=10,3",
    "--fabric-offsets=4,1",
    "--params=width:3,height:1,REDUCE_COLOR_ID:8",
    "--memcpy",
    "--channels=1",
    "--width-west-buf=0",
    "--width-east-buf=0",
    "-o",
    "out",
    "--out-routes",
]
VERSION_PROBE_ARGV: Final = ["cslc-version-probe", "--version"]
EXPECTED_VERSION_STDOUT: Final = b"CSL version 2.10 (Cerebras SDK)\n"
CSLC_SHA256: Final = "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
CSLC_SIZE_BYTES: Final = 413
VERSION_PROBE_SHA256: Final = CONTROL_BINDINGS["version_probe"]["sha256"]
VERSION_PROBE_SIZE_BYTES: Final = CONTROL_BINDINGS["version_probe"]["size_bytes"]
WORKER_TIMEOUT_SECONDS: Final = 60
WORKER_MAX_STREAM_BYTES: Final = 4 * 1024 * 1024
WORKER_MAX_TREE_ENTRIES: Final = 100_000
WORKER_MAX_TREE_BYTES: Final = 2 * 1024 * 1024 * 1024
WORKER_INVOCATION_LIMITS: Final = {
    "max_stream_bytes_per_stream": WORKER_MAX_STREAM_BYTES,
    "max_tree_bytes": WORKER_MAX_TREE_BYTES,
    "max_tree_entries": WORKER_MAX_TREE_ENTRIES,
    "timeout_seconds": WORKER_TIMEOUT_SECONDS,
}

MAX_RECEIPT_BYTES: Final = 64 * 1024 * 1024
MAX_EMBEDDED_JSON_BYTES: Final = 32 * 1024 * 1024
MAX_STREAM_CAPTURE_BYTES: Final = 16 * 1024 * 1024
MAX_STREAM_TOTAL_BYTES: Final = 64 * 1024 * 1024
MAX_TREE_ENTRIES: Final = 100_000
MAX_TREE_BYTES: Final = 2 * 1024 * 1024 * 1024
MAX_CENSUS_ROWS: Final = 4096
MAX_JSON_DEPTH: Final = 64
MAX_JSON_CONTAINER_ITEMS: Final = 300_000
MONITOR_INTERVAL_MILLISECONDS: Final = 50

_HEX64 = re.compile(r"[0-9a-f]{64}")
_HEX40 = re.compile(r"[0-9a-f]{40}")
_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z")
_MODE = re.compile(r"0[0-7]{3}")
_RUN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


class D0ContractError(ValueError):
    """The D0 receipt is malformed, noncanonical, or nonqualifying."""


def canonical_json_bytes(value: object) -> bytes:
    """Return canonical ASCII JSON without a trailing newline."""

    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError) as error:
        raise D0ContractError("value is not canonical-JSON encodable") from error


def receipt_sha256(payload: bytes) -> str:
    """Return the SHA-256 of exact retained receipt bytes."""

    if not isinstance(payload, bytes):
        raise D0ContractError("receipt payload is not bytes")
    return hashlib.sha256(payload).hexdigest()


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise D0ContractError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise D0ContractError(f"non-finite JSON value {value!r}")


def _check_structure(value: object, *, depth: int = 0) -> int:
    if depth > MAX_JSON_DEPTH:
        raise D0ContractError("JSON nesting exceeds the bound")
    if isinstance(value, dict):
        count = len(value)
        for key, item in value.items():
            if not isinstance(key, str):
                raise D0ContractError("JSON object key is not text")
            count += _check_structure(item, depth=depth + 1)
    elif isinstance(value, list):
        count = len(value)
        for item in value:
            count += _check_structure(item, depth=depth + 1)
    else:
        count = 0
    if count > MAX_JSON_CONTAINER_ITEMS:
        raise D0ContractError("JSON container count exceeds the bound")
    return count


def _load_canonical_object(
    payload: bytes,
    *,
    context: str,
    maximum_bytes: int,
) -> dict[str, object]:
    if not isinstance(payload, bytes) or len(payload) > maximum_bytes:
        raise D0ContractError(f"{context} byte bound differs")
    try:
        text = payload.decode("ascii")
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as error:
        raise D0ContractError(f"{context} is not strict ASCII JSON") from error
    if not isinstance(value, dict):
        raise D0ContractError(f"{context} root is not an object")
    _check_structure(value)
    if payload != canonical_json_bytes(value) + b"\n":
        raise D0ContractError(f"{context} is not canonical ASCII JSON plus one newline")
    return value


def load_receipt_bytes(payload: bytes) -> dict[str, object]:
    """Load and fully validate one strict canonical D0 receipt."""

    value = _load_canonical_object(
        payload,
        context="receipt",
        maximum_bytes=MAX_RECEIPT_BYTES,
    )
    validate_receipt(value)
    return value


def _object(value: object, context: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise D0ContractError(f"{context} is not an object")
    return value


def _array(value: object, context: str) -> list[object]:
    if not isinstance(value, list):
        raise D0ContractError(f"{context} is not an array")
    return value


def _keys(
    value: dict[str, object],
    expected: set[str],
    context: str,
) -> None:
    if set(value) != expected:
        raise D0ContractError(f"{context} fields differ")


def _text(value: object, context: str, *, nonempty: bool = True) -> str:
    if not isinstance(value, str) or (nonempty and not value):
        raise D0ContractError(f"{context} is not valid text")
    return value


def _boolean(value: object, context: str) -> bool:
    if type(value) is not bool:
        raise D0ContractError(f"{context} is not Boolean")
    return value


def _integer(
    value: object,
    context: str,
    *,
    minimum: int = 0,
    maximum: int | None = None,
) -> int:
    if type(value) is not int or value < minimum:
        raise D0ContractError(f"{context} is not an integer >= {minimum}")
    if maximum is not None and value > maximum:
        raise D0ContractError(f"{context} exceeds its bound")
    return value


def _hex(
    value: object,
    context: str,
    *,
    pattern: re.Pattern[str] = _HEX64,
) -> str:
    text = _text(value, context)
    if pattern.fullmatch(text) is None:
        raise D0ContractError(f"{context} is not lowercase hexadecimal")
    return text


def _timestamp(value: object, context: str) -> str:
    text = _text(value, context)
    if _UTC.fullmatch(text) is None:
        raise D0ContractError(f"{context} is not canonical UTC")
    return text


def _mode(value: object, context: str, *, writable_ok: bool = False) -> str:
    text = _text(value, context)
    if _MODE.fullmatch(text) is None:
        raise D0ContractError(f"{context} is not a four-digit octal mode")
    if not writable_ok and int(text, 8) & 0o022:
        raise D0ContractError(f"{context} grants group/other write")
    return text


def _safe_relative(value: object, context: str) -> str:
    text = _text(value, context)
    path = PurePosixPath(text)
    if (
        "\\" in text
        or path.is_absolute()
        or "." in path.parts
        or ".." in path.parts
        or str(path) != text
    ):
        raise D0ContractError(f"{context} is not a safe relative path")
    return text


def _absolute(value: object, context: str) -> str:
    text = _text(value, context)
    path = PurePosixPath(text)
    if not path.is_absolute() or "." in path.parts or ".." in path.parts:
        raise D0ContractError(f"{context} is not a normalized absolute path")
    return text


def _under(value: object, parent: PurePosixPath, context: str) -> str:
    text = _absolute(value, context)
    try:
        PurePosixPath(text).relative_to(parent)
    except ValueError as error:
        raise D0ContractError(f"{context} escapes its retained root") from error
    return text


def expected_environment(
    *,
    campaign_root: str,
    repository_root: str,
) -> dict[str, str]:
    """Return the sole literal D0 process environment."""

    campaign = PurePosixPath(campaign_root)
    repository = PurePosixPath(repository_root)
    return {
        "APPTAINER_CACHEDIR": str(campaign / "apptainer-cache"),
        "APPTAINER_TMPDIR": str(campaign / "apptainer-tmp"),
        "CEREBRAS_INSTALL_PATH": str(SDK_DIRECTORY),
        "HOME": str(campaign / "home"),
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": f"{SDK_DIRECTORY}:/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": str(repository),
        "TZ": "UTC",
    }


def _validate_attempt(raw: object) -> dict[str, object]:
    value = _object(raw, "attempt")
    _keys(
        value,
        {
            "campaign_root",
            "campaign_root_mode_octal",
            "ended_utc",
            "freshly_created",
            "observation_class",
            "one_shot_claim",
            "rerun_permitted",
            "run_name",
            "started_utc",
        },
        "attempt",
    )
    if value["run_name"] != RUN_NAME:
        raise D0ContractError("attempt.run_name differs")
    if value["observation_class"] != OBSERVATION_CLASS:
        raise D0ContractError("attempt observation class differs")
    if value["campaign_root"] != str(CAMPAIGN_ROOT):
        raise D0ContractError("attempt campaign root differs")
    if value["campaign_root_mode_octal"] != "0700":
        raise D0ContractError("attempt campaign-root mode differs")
    if (
        _boolean(value["freshly_created"], "attempt.freshly_created") is not True
        or _boolean(value["rerun_permitted"], "attempt.rerun_permitted") is not False
    ):
        raise D0ContractError("attempt freshness/one-shot policy differs")
    started = _timestamp(value["started_utc"], "attempt.started_utc")
    ended = _timestamp(value["ended_utc"], "attempt.ended_utc")
    if started > ended:
        raise D0ContractError("attempt timestamps are reversed")
    claim = _object(value["one_shot_claim"], "attempt.one_shot_claim")
    _keys(
        claim,
        {"mode_octal", "path", "sha256", "size_bytes"},
        "attempt.one_shot_claim",
    )
    if (
        claim["path"] != str(CAMPAIGN_ROOT / ATTEMPT_CLAIM_NAME)
        or claim["mode_octal"] != "0600"
        or claim["size_bytes"] != len(ATTEMPT_CLAIM_PAYLOAD)
        or claim["sha256"] != hashlib.sha256(ATTEMPT_CLAIM_PAYLOAD).hexdigest()
    ):
        raise D0ContractError("attempt one-shot claim differs")
    return value


def _source_artifact_digest(value: object, context: str) -> str:
    text = _text(value, context)
    if not text.startswith("sha256:") or _HEX64.fullmatch(text[7:]) is None:
        raise D0ContractError(f"{context} is not a sha256 artifact digest")
    return text


def _validate_source_qualification(
    raw: object,
    *,
    head: str,
    source_tag_object: str,
    tree: str,
    manifest_path: str,
    manifest_sha256: str,
    manifest_size_bytes: int,
) -> dict[str, object]:
    value = _object(raw, "source.source_qualification")
    _keys(
        value,
        {"causal_chain_complete", "controls", "pretag", "tagged"},
        "source.source_qualification",
    )
    if (
        _boolean(
            value["causal_chain_complete"],
            "source.source_qualification.causal_chain_complete",
        )
        is not True
    ):
        raise D0ContractError("source qualification causal chain is incomplete")

    controls = _object(
        value["controls"],
        "source.source_qualification.controls",
    )
    _keys(
        controls,
        set(SOURCE_QUALIFICATION_CONTROL_PATHS),
        "source.source_qualification.controls",
    )
    for role, expected_path in SOURCE_QUALIFICATION_CONTROL_PATHS.items():
        record = _object(
            controls[role],
            f"source.source_qualification.controls.{role}",
        )
        _keys(
            record,
            {"path", "sha256", "size_bytes"},
            f"source.source_qualification.controls.{role}",
        )
        if (
            _safe_relative(
                record["path"],
                f"source.source_qualification.controls.{role}.path",
            )
            != expected_path
        ):
            raise D0ContractError(f"source qualification control {role} path differs")
        _hex(
            record["sha256"],
            f"source.source_qualification.controls.{role}.sha256",
        )
        _integer(
            record["size_bytes"],
            f"source.source_qualification.controls.{role}.size_bytes",
            minimum=1,
            maximum=MAX_EMBEDDED_JSON_BYTES,
        )
    if controls["source_manifest"] != {
        "path": manifest_path,
        "sha256": manifest_sha256,
        "size_bytes": manifest_size_bytes,
    }:
        raise D0ContractError("source manifest identity differs within source")

    pretag = _object(value["pretag"], "source.source_qualification.pretag")
    _keys(
        pretag,
        {
            "artifacts",
            "designated_replica",
            "job_id",
            "outer_result_sha256",
            "receipt_sha256",
            "run_attempt",
            "run_id",
            "status",
        },
        "source.source_qualification.pretag",
    )
    run_id = _integer(
        pretag["run_id"],
        "source.source_qualification.pretag.run_id",
        minimum=1,
    )
    if (
        pretag["status"] != "qualified"
        or pretag["designated_replica"] != 1
        or pretag["run_attempt"] != 1
    ):
        raise D0ContractError("source pretag qualification policy differs")
    _integer(
        pretag["job_id"],
        "source.source_qualification.pretag.job_id",
        minimum=1,
    )
    _hex(
        pretag["outer_result_sha256"],
        "source.source_qualification.pretag.outer_result_sha256",
    )
    _hex(
        pretag["receipt_sha256"],
        "source.source_qualification.pretag.receipt_sha256",
    )
    artifacts = _array(
        pretag["artifacts"],
        "source.source_qualification.pretag.artifacts",
    )
    if len(artifacts) != 3:
        raise D0ContractError("source pretag must retain exactly three replicas")
    artifact_ids: set[int] = set()
    for index, raw_artifact in enumerate(artifacts, start=1):
        context = f"source.source_qualification.pretag.artifacts[{index - 1}]"
        artifact = _object(raw_artifact, context)
        _keys(
            artifact,
            {"digest", "id", "name", "replica", "size_bytes"},
            context,
        )
        artifact_id = _integer(artifact["id"], f"{context}.id", minimum=1)
        if artifact_id in artifact_ids:
            raise D0ContractError("source pretag artifact IDs are not distinct")
        artifact_ids.add(artifact_id)
        if artifact["replica"] != index:
            raise D0ContractError("source pretag artifacts are not ordered 1..3")
        expected_name = f"exp016-d0-source-v3-pretag-replica-{index}-{head}-{run_id}-1"
        if artifact["name"] != expected_name:
            raise D0ContractError("source pretag artifact name differs")
        _source_artifact_digest(artifact["digest"], f"{context}.digest")
        _integer(
            artifact["size_bytes"],
            f"{context}.size_bytes",
            minimum=1,
            maximum=MAX_TREE_BYTES,
        )

    tagged = _object(value["tagged"], "source.source_qualification.tagged")
    _keys(
        tagged,
        {
            "artifact",
            "job_id",
            "outer_result_sha256",
            "receipt_sha256",
            "run_attempt",
            "run_id",
            "source_tag_commit",
            "source_tag_object",
            "source_tag_tree",
            "status",
        },
        "source.source_qualification.tagged",
    )
    tagged_run_id = _integer(
        tagged["run_id"],
        "source.source_qualification.tagged.run_id",
        minimum=1,
    )
    if (
        tagged["status"] != "qualified"
        or tagged["run_attempt"] != 1
        or tagged["source_tag_commit"] != head
        or tagged["source_tag_object"] != source_tag_object
        or tagged["source_tag_tree"] != tree
    ):
        raise D0ContractError("source tagged qualification binding differs")
    _integer(
        tagged["job_id"],
        "source.source_qualification.tagged.job_id",
        minimum=1,
    )
    _hex(
        tagged["outer_result_sha256"],
        "source.source_qualification.tagged.outer_result_sha256",
    )
    _hex(
        tagged["receipt_sha256"],
        "source.source_qualification.tagged.receipt_sha256",
    )
    artifact = _object(
        tagged["artifact"],
        "source.source_qualification.tagged.artifact",
    )
    _keys(
        artifact,
        {"digest", "id", "name", "size_bytes"},
        "source.source_qualification.tagged.artifact",
    )
    _integer(
        artifact["id"],
        "source.source_qualification.tagged.artifact.id",
        minimum=1,
    )
    if artifact["name"] != f"exp016-d0-source-v3-{head}-{tagged_run_id}-1":
        raise D0ContractError("source tagged artifact name differs")
    _source_artifact_digest(
        artifact["digest"],
        "source.source_qualification.tagged.artifact.digest",
    )
    _integer(
        artifact["size_bytes"],
        "source.source_qualification.tagged.artifact.size_bytes",
        minimum=1,
        maximum=MAX_TREE_BYTES,
    )
    return value


def _validate_source(raw: object) -> dict[str, object]:
    value = _object(raw, "source")
    _keys(
        value,
        {
            "clean",
            "contract_diff_allowlist",
            "contract_diff_matches",
            "detached_head",
            "exact_tags",
            "head",
            "manifest_entry_count",
            "manifest_path",
            "manifest_records_sha256",
            "manifest_sha256",
            "manifest_size_bytes",
            "manifest_workspace_equal",
            "origin",
            "parent_v4_commit",
            "qualification_tag_object",
            "parent_v4_is_ancestor",
            "parent_v4_tag",
            "parent_v4_tag_object",
            "parent_v4_tree",
            "repository_root",
            "requested_source_tag",
            "source_tag_object",
            "source_tag_points_to_head",
            "source_qualification",
            "tree",
        },
        "source",
    )
    for name in (
        "clean",
        "contract_diff_matches",
        "detached_head",
        "manifest_workspace_equal",
        "parent_v4_is_ancestor",
        "source_tag_points_to_head",
    ):
        if _boolean(value[name], f"source.{name}") is not True:
            raise D0ContractError(f"source.{name} is not true")
    if value["origin"] != EXPECTED_ORIGIN:
        raise D0ContractError("source origin differs")
    repository_root = _absolute(
        value["repository_root"],
        "source.repository_root",
    )
    if value["requested_source_tag"] != EXPECTED_SOURCE_TAG:
        raise D0ContractError("source requested tag differs")
    exact_tags = _array(value["exact_tags"], "source.exact_tags")
    if exact_tags != EXPECTED_HEAD_TAGS:
        raise D0ContractError("source exact-tags set differs")
    head = _hex(value["head"], "source.head", pattern=_HEX40)
    tree = _hex(value["tree"], "source.tree", pattern=_HEX40)
    source_tag_object = _hex(
        value["source_tag_object"],
        "source.source_tag_object",
        pattern=_HEX40,
    )
    _hex(
        value["qualification_tag_object"],
        "source.qualification_tag_object",
        pattern=_HEX40,
    )
    if (
        value["parent_v4_tag"] != PARENT_G1S_TAG
        or value["parent_v4_tag_object"] != PARENT_G1S_TAG_OBJECT
        or value["parent_v4_commit"] != PARENT_G1S_COMMIT
        or value["parent_v4_tree"] != PARENT_G1S_TREE
    ):
        raise D0ContractError("source parent-v4 binding differs")
    if value["manifest_path"] != SOURCE_MANIFEST_PATH:
        raise D0ContractError("source manifest path differs")
    _hex(value["manifest_sha256"], "source.manifest_sha256")
    _hex(
        value["manifest_records_sha256"],
        "source.manifest_records_sha256",
    )
    _integer(
        value["manifest_entry_count"],
        "source.manifest_entry_count",
        minimum=1,
        maximum=MAX_TREE_ENTRIES,
    )
    _integer(
        value["manifest_size_bytes"],
        "source.manifest_size_bytes",
        minimum=1,
        maximum=MAX_EMBEDDED_JSON_BYTES,
    )
    allowlist = _array(
        value["contract_diff_allowlist"],
        "source.contract_diff_allowlist",
    )
    paths = [
        _safe_relative(item, f"source.contract_diff_allowlist[{index}]")
        for index, item in enumerate(allowlist)
    ]
    if not paths or paths != sorted(set(paths)):
        raise D0ContractError("source contract diff allowlist is not unique/sorted")
    for required in (
        FROZEN_CONTRACT_PATH,
        str(CONTROL_BINDINGS["runner"]["path"]),
        str(CONTROL_BINDINGS["verifier"]["path"]),
    ):
        if required not in paths:
            raise D0ContractError("source contract diff allowlist omits a D0 control")
    _validate_source_qualification(
        value["source_qualification"],
        head=head,
        source_tag_object=source_tag_object,
        tree=tree,
        manifest_path=str(value["manifest_path"]),
        manifest_sha256=str(value["manifest_sha256"]),
        manifest_size_bytes=int(value["manifest_size_bytes"]),
    )
    value["_validated_repository_root"] = repository_root
    return value


def _validate_source_contract_binding(
    source: dict[str, object],
    contract_record: dict[str, object],
) -> None:
    qualification = _object(
        source["source_qualification"],
        "source.source_qualification",
    )
    controls = _object(
        qualification["controls"],
        "source.source_qualification.controls",
    )
    expected = {
        "path": contract_record["path"],
        "sha256": contract_record["sha256"],
        "size_bytes": contract_record["size_bytes"],
    }
    if controls["contract"] != expected:
        raise D0ContractError("source qualification/top contract identity differs")


def _validate_contract(
    raw: object,
    *,
    repository_root: str,
) -> dict[str, object]:
    value = _object(raw, "contract")
    _keys(
        value,
        {"mode_octal", "path", "resolved_path", "sha256", "size_bytes"},
        "contract",
    )
    if value["path"] != FROZEN_CONTRACT_PATH:
        raise D0ContractError("contract path differs")
    if value["resolved_path"] != str(
        PurePosixPath(repository_root) / FROZEN_CONTRACT_PATH
    ):
        raise D0ContractError("contract resolved path differs")
    if _mode(value["mode_octal"], "contract.mode_octal") != "0644":
        raise D0ContractError("contract mode differs")
    _hex(value["sha256"], "contract.sha256")
    _integer(
        value["size_bytes"],
        "contract.size_bytes",
        minimum=1,
        maximum=MAX_EMBEDDED_JSON_BYTES,
    )
    return value


def _validate_controls(
    raw: object,
    *,
    contract_record: dict[str, object],
) -> None:
    value = _object(raw, "controls")
    if set(value) != set(CONTROL_BINDINGS):
        raise D0ContractError("controls roles differ")
    for role, expected in CONTROL_BINDINGS.items():
        record = _object(value[role], f"controls.{role}")
        _keys(
            record,
            {"mode_octal", "path", "sha256", "size_bytes"},
            f"controls.{role}",
        )
        if (
            record["path"] != expected["path"]
            or record["mode_octal"] != expected["mode_octal"]
        ):
            raise D0ContractError(f"controls.{role} path/mode differs")
        _safe_relative(record["path"], f"controls.{role}.path")
        digest = _hex(record["sha256"], f"controls.{role}.sha256")
        size = _integer(
            record["size_bytes"],
            f"controls.{role}.size_bytes",
            minimum=1,
            maximum=MAX_EMBEDDED_JSON_BYTES,
        )
        if expected["sha256"] is not None and digest != expected["sha256"]:
            raise D0ContractError(f"controls.{role}.sha256 differs")
        if expected["size_bytes"] is not None and size != expected["size_bytes"]:
            raise D0ContractError(f"controls.{role}.size_bytes differs")
    frozen = _object(value["contract"], "controls.contract")
    if any(
        frozen[name] != contract_record[name]
        for name in ("mode_octal", "path", "sha256", "size_bytes")
    ):
        raise D0ContractError("contract identity differs between sections")


def _validate_environment(
    raw: object,
    *,
    repository_root: str,
) -> str:
    value = _object(raw, "environment")
    _keys(value, {"literal", "sha256"}, "environment")
    literal = _object(value["literal"], "environment.literal")
    if not all(
        isinstance(key, str) and isinstance(item, str) for key, item in literal.items()
    ):
        raise D0ContractError("environment.literal is not text-to-text")
    expected = expected_environment(
        campaign_root=str(CAMPAIGN_ROOT),
        repository_root=repository_root,
    )
    if literal != expected:
        raise D0ContractError("literal environment differs")
    digest = hashlib.sha256(canonical_json_bytes(literal)).hexdigest()
    if value["sha256"] != digest:
        raise D0ContractError("environment digest differs")
    return digest


def _validate_g1s(raw: object) -> None:
    value = _object(raw, "g1s_evidence")
    _keys(
        value,
        {"final_tagged_replica", "parent_source_qualification", "qualified"},
        "g1s_evidence",
    )
    if _boolean(value["qualified"], "g1s_evidence.qualified") is not True:
        raise D0ContractError("G1-S evidence is not qualified")
    parent = _object(
        value["parent_source_qualification"],
        "g1s_evidence.parent_source_qualification",
    )
    _keys(
        parent,
        {
            "commit",
            "source_gate_outer_result_sha256",
            "source_gate_receipt_sha256",
            "source_manifest",
            "status",
            "tag",
            "tag_object",
            "tree",
        },
        "g1s_evidence.parent_source_qualification",
    )
    if (
        parent["commit"] != PARENT_G1S_COMMIT
        or parent["source_gate_outer_result_sha256"] != PARENT_G1S_OUTER_SHA256
        or parent["source_gate_receipt_sha256"] != PARENT_G1S_RECEIPT_SHA256
        or parent["tag"] != PARENT_G1S_TAG
        or parent["tag_object"] != PARENT_G1S_TAG_OBJECT
        or parent["tree"] != PARENT_G1S_TREE
        or parent["status"] != "qualified"
    ):
        raise D0ContractError("G1-S parent source qualification differs")
    manifest = _object(
        parent["source_manifest"],
        "g1s_evidence.parent_source_qualification.source_manifest",
    )
    expected_manifest = {
        "entry_count": 219,
        "path": PARENT_G1S_MANIFEST_PATH,
        "records_sha256": PARENT_G1S_MANIFEST_RECORDS_SHA256,
        "sha256": PARENT_G1S_MANIFEST_SHA256,
        "size_bytes": PARENT_G1S_MANIFEST_SIZE_BYTES,
    }
    if manifest != expected_manifest:
        raise D0ContractError("G1-S parent source manifest differs")
    final = _object(
        value["final_tagged_replica"],
        "g1s_evidence.final_tagged_replica",
    )
    expected_final = {
        "artifact_digest": FINAL_G1S_ARTIFACT_DIGEST,
        "artifact_id": FINAL_G1S_ARTIFACT_ID,
        "artifact_name": FINAL_G1S_ARTIFACT_NAME,
        "artifact_size_bytes": FINAL_G1S_ARTIFACT_SIZE_BYTES,
        "job_id": FINAL_G1S_JOB_ID,
        "junit_sha256": FINAL_G1S_JUNIT_SHA256,
        "outer_result_sha256": FINAL_G1S_OUTER_SHA256,
        "receipt_sha256": FINAL_G1S_RECEIPT_SHA256,
        "run_attempt": FINAL_G1S_RUN_ATTEMPT,
        "run_id": FINAL_G1S_RUN_ID,
        "status": "qualified",
        "stderr_sha256": FINAL_G1S_STDERR_SHA256,
        "stdout_sha256": FINAL_G1S_STDOUT_SHA256,
    }
    if final != expected_final:
        raise D0ContractError("G1-S final tagged replica differs")


def _validate_g1l(raw: object) -> None:
    value = _object(raw, "g1l_evidence")
    _keys(
        value,
        {
            "claim_path",
            "claim_sha256",
            "live_verification_result",
            "live_verification_sha256",
            "qualified",
            "receipt_path",
            "receipt_sha256",
            "run_name",
            "sidecar_path",
            "sidecar_sha256",
            "status",
        },
        "g1l_evidence",
    )
    expected_scalars = {
        "claim_path": str(G1L_CLAIM_PATH),
        "claim_sha256": G1L_CLAIM_SHA256,
        "live_verification_sha256": G1L_LIVE_VERIFICATION_SHA256,
        "qualified": True,
        "receipt_path": str(G1L_RECEIPT_PATH),
        "receipt_sha256": G1L_RECEIPT_SHA256,
        "run_name": RUN_NAME,
        "sidecar_path": str(G1L_SIDECAR_PATH),
        "sidecar_sha256": G1L_SIDECAR_SHA256,
        "status": "verified-qualified",
    }
    for name, expected in expected_scalars.items():
        if value[name] != expected:
            raise D0ContractError(f"g1l_evidence.{name} differs")
    if value["live_verification_result"] != G1L_LIVE_VERIFICATION_RESULT:
        raise D0ContractError("G1-L live verification result differs")
    live_payload = canonical_json_bytes(value["live_verification_result"]) + b"\n"
    if hashlib.sha256(live_payload).hexdigest() != G1L_LIVE_VERIFICATION_SHA256:
        raise D0ContractError("G1-L live verification byte binding differs")


def _validate_host(raw: object) -> None:
    value = _object(raw, "host")
    if value != EXPECTED_HOST:
        raise D0ContractError("same-host G1-L continuity differs")


def _validate_network_identity(
    raw: object,
    context: str,
    *,
    expected_path: str,
) -> None:
    value = _object(raw, context)
    _keys(
        value,
        {"path", "resolved_path", "sha256", "size_bytes"},
        context,
    )
    if value["path"] != expected_path:
        raise D0ContractError(f"{context}.path differs")
    _absolute(value["resolved_path"], f"{context}.resolved_path")
    _hex(value["sha256"], f"{context}.sha256")
    _integer(
        value["size_bytes"],
        f"{context}.size_bytes",
        maximum=1_048_576,
    )


def _validate_network(raw: object) -> None:
    value = _object(raw, "network")
    _keys(
        value,
        {
            "endpoint_aliases_present",
            "endpoint_keys_present",
            "post",
            "pre",
        },
        "network",
    )
    if value["endpoint_aliases_present"] != [] or value["endpoint_keys_present"] != []:
        raise D0ContractError("endpoint environment is present")
    expected_paths = {
        "ipv4_route": "/proc/net/route",
        "ipv6_route": "/proc/net/ipv6_route",
        "net_dev": "/proc/net/dev",
        "resolv_conf": "/etc/resolv.conf",
    }
    for phase in ("pre", "post"):
        snapshot = _object(value[phase], f"network.{phase}")
        if set(snapshot) != set(expected_paths):
            raise D0ContractError(f"network.{phase} fields differ")
        for name, path in expected_paths.items():
            _validate_network_identity(
                snapshot[name],
                f"network.{phase}.{name}",
                expected_path=path,
            )


def _expected_tcb_records(repository_root: str) -> list[dict[str, object]]:
    probe = PurePosixPath(repository_root) / CONTROL_BINDINGS["version_probe"]["path"]
    records = [
        {
            "mode_octal": "0755",
            "path": str(APPTAINER_PATH),
            "resolved_path": str(APPTAINER_PATH),
            "role": "apptainer",
            "sha256": (
                "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583"
            ),
            "size_bytes": 47_876_784,
        },
        {
            "mode_octal": "0755",
            "path": str(CSLC_PATH),
            "resolved_path": str(CSLC_PATH),
            "role": "cslc",
            "sha256": (
                "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
            ),
            "size_bytes": 413,
        },
        {
            "mode_octal": "0755",
            "path": str(CS_PYTHON_PATH),
            "resolved_path": str(CS_PYTHON_PATH),
            "role": "cs_python",
            "sha256": (
                "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
            ),
            "size_bytes": 881,
        },
        {
            "mode_octal": "0755",
            "path": str(IN_SIF_CSLC_DRIVER_PATH),
            "resolved_path": str(IN_SIF_CSLC_DRIVER_PATH),
            "role": "in_sif_cslc_driver",
            "sha256": (
                "2e9df78a57195087745d02dd4df6ca8880976fa4634ed23ad358544643312e35"
            ),
            "size_bytes": 117_616,
        },
        {
            "mode_octal": "0755",
            "path": str(IN_SIF_PYTHON_PATH),
            "resolved_path": str(IN_SIF_PYTHON_RESOLVED_PATH),
            "role": "in_sif_python",
            "sha256": (
                "39803b35bcbcc580b50c12f32341a4fd61f0c389fa071f00a04c53d4f68773f7"
            ),
            "size_bytes": 28_448,
        },
        {
            "mode_octal": "0755",
            "path": str(SDK_DEBUG_SHELL_PATH),
            "resolved_path": str(SDK_DEBUG_SHELL_PATH),
            "role": "sdk_debug_shell",
            "sha256": (
                "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
            ),
            "size_bytes": 2_054,
        },
        {
            "mode_octal": "0755",
            "path": str(SDK_SIF_PATH),
            "resolved_path": str(SDK_SIF_PATH),
            "role": "sdk_sif",
            "sha256": (
                "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
            ),
            "size_bytes": 3_456_897_024,
        },
        {
            "mode_octal": "0755",
            "path": str(probe),
            "resolved_path": str(probe),
            "role": "version_probe",
            "sha256": CONTROL_BINDINGS["version_probe"]["sha256"],
            "size_bytes": CONTROL_BINDINGS["version_probe"]["size_bytes"],
        },
        {
            "mode_octal": "0755",
            "path": str(VERSION_PROBE_INTERPRETER_PATH),
            "resolved_path": str(VERSION_PROBE_INTERPRETER_PATH),
            "role": "version_probe_interpreter",
            "sha256": (
                "86d31f6fb799e91fa21bad341484564510ca287703a16e9e46c53338776f4f42"
            ),
            "size_bytes": 129_784,
        },
    ]
    return sorted(records, key=lambda item: str(item["role"]))


def expected_external_tcb_records(repository_root: str) -> list[dict[str, object]]:
    """Return the exact nine-record D0 continuity projection.

    The two ``in_sif_*`` rows are logical identities observed through the
    qualified container probes; they are not asserted to be host-stat paths.
    """

    return _expected_tcb_records(repository_root)


def _validate_external_tcb(raw: object, *, repository_root: str) -> None:
    value = _object(raw, "external_tcb")
    _keys(
        value,
        {
            "g1l_external_tcb_sha256",
            "post",
            "post_sha256",
            "pre",
            "pre_sha256",
            "unchanged",
        },
        "external_tcb",
    )
    _hex(
        value["g1l_external_tcb_sha256"],
        "external_tcb.g1l_external_tcb_sha256",
    )
    expected = _expected_tcb_records(repository_root)
    if value["pre"] != expected or value["post"] != expected:
        raise D0ContractError("external TCB continuity projection differs")
    digest = hashlib.sha256(canonical_json_bytes(expected)).hexdigest()
    if (
        value["pre_sha256"] != digest
        or value["post_sha256"] != digest
        or _boolean(value["unchanged"], "external_tcb.unchanged") is not True
    ):
        raise D0ContractError("external TCB pre/post binding differs")


def _validate_census(raw: object, context: str) -> None:
    rows = _array(raw, context)
    if len(rows) > MAX_CENSUS_ROWS:
        raise D0ContractError(f"{context} exceeds its row bound")
    normalized: list[tuple[int, int]] = []
    for index, raw_row in enumerate(rows):
        row = _object(raw_row, f"{context}[{index}]")
        _keys(
            row,
            {"cgroup", "comm", "gid", "pid", "ppid", "start_ticks", "uid"},
            f"{context}[{index}]",
        )
        _text(row["cgroup"], f"{context}[{index}].cgroup")
        _text(row["comm"], f"{context}[{index}].comm")
        for name in ("gid", "pid", "ppid", "start_ticks", "uid"):
            _integer(row[name], f"{context}[{index}].{name}")
        normalized.append((row["pid"], row["start_ticks"]))
    if normalized != sorted(set(normalized)):
        raise D0ContractError(f"{context} is not unique/sorted")


def _validate_exclusivity(raw: object) -> None:
    value = _object(raw, "exclusivity")
    _keys(
        value,
        {
            "cleanup_verified",
            "lock",
            "monitor",
            "post_census",
            "pre_census",
            "unexpected_post",
            "unexpected_pre",
        },
        "exclusivity",
    )
    lock = _object(value["lock"], "exclusivity.lock")
    _keys(
        lock,
        {"acquired", "mode_octal", "path", "shared_across_campaigns"},
        "exclusivity.lock",
    )
    if (
        lock["path"] != str(SHARED_LOCK_PATH)
        or lock["mode_octal"] != "0600"
        or _boolean(lock["acquired"], "exclusivity.lock.acquired") is not True
        or _boolean(
            lock["shared_across_campaigns"],
            "exclusivity.lock.shared_across_campaigns",
        )
        is not True
    ):
        raise D0ContractError("exclusive shared lock differs")
    monitor = _object(value["monitor"], "exclusivity.monitor")
    _keys(
        monitor,
        {
            "anomalies",
            "complete",
            "interval_milliseconds",
            "sample_count",
            "started_before_processes",
            "stopped_after_processes",
        },
        "exclusivity.monitor",
    )
    if (
        monitor["anomalies"] != []
        or monitor["interval_milliseconds"] != MONITOR_INTERVAL_MILLISECONDS
        or _boolean(monitor["complete"], "exclusivity.monitor.complete") is not True
        or _boolean(
            monitor["started_before_processes"],
            "exclusivity.monitor.started_before_processes",
        )
        is not True
        or _boolean(
            monitor["stopped_after_processes"],
            "exclusivity.monitor.stopped_after_processes",
        )
        is not True
        or _integer(
            monitor["sample_count"],
            "exclusivity.monitor.sample_count",
            minimum=1,
        )
        < 1
    ):
        raise D0ContractError("exclusivity monitor differs")
    if (
        value["unexpected_pre"] != []
        or value["unexpected_post"] != []
        or _boolean(
            value["cleanup_verified"],
            "exclusivity.cleanup_verified",
        )
        is not True
    ):
        raise D0ContractError("exclusivity census/cleanup differs")
    _validate_census(value["pre_census"], "exclusivity.pre_census")
    _validate_census(value["post_census"], "exclusivity.post_census")


def _decode_stream(
    raw: object,
    context: str,
    *,
    require_complete: bool,
) -> bytes:
    value = _object(raw, context)
    _keys(
        value,
        {
            "captured_base64",
            "captured_bytes",
            "sha256",
            "total_bytes",
            "truncated",
        },
        context,
    )
    encoded = _text(
        value["captured_base64"],
        f"{context}.captured_base64",
        nonempty=False,
    )
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError) as error:
        raise D0ContractError(f"{context} base64 is invalid") from error
    if base64.b64encode(payload).decode("ascii") != encoded:
        raise D0ContractError(f"{context} base64 is not canonical")
    captured = _integer(
        value["captured_bytes"],
        f"{context}.captured_bytes",
        maximum=MAX_STREAM_CAPTURE_BYTES,
    )
    total = _integer(
        value["total_bytes"],
        f"{context}.total_bytes",
        maximum=MAX_STREAM_TOTAL_BYTES,
    )
    truncated = _boolean(value["truncated"], f"{context}.truncated")
    if (
        captured != len(payload)
        or total < captured
        or truncated is not (total > captured)
    ):
        raise D0ContractError(f"{context} capture accounting differs")
    if require_complete and (truncated or total != captured):
        raise D0ContractError(f"{context} is incomplete")
    if not truncated and value["sha256"] != hashlib.sha256(payload).hexdigest():
        raise D0ContractError(f"{context}.sha256 differs")
    _hex(value["sha256"], f"{context}.sha256")
    return payload


_PROCESS_KEYS = {
    "argv",
    "capture_complete",
    "cwd",
    "duration_ns",
    "ended_utc",
    "environment_sha256",
    "executable",
    "exit_status",
    "group_termination_attempted",
    "group_termination_result",
    "interruption_signal",
    "output_limit_exceeded",
    "started_utc",
    "stderr",
    "stdout",
    "timed_out",
}


def _validate_process(
    raw: object,
    context: str,
    *,
    attempt_started: str,
    attempt_ended: str,
    environment_sha256: str,
    expected_argv: list[str],
    expected_executable: str,
    require_success: bool,
) -> dict[str, object]:
    value = _object(raw, context)
    _keys(value, _PROCESS_KEYS, context)
    argv = _array(value["argv"], f"{context}.argv")
    if argv != expected_argv:
        raise D0ContractError(f"{context}.argv differs")
    cwd = _under(value["cwd"], CAMPAIGN_ROOT, f"{context}.cwd")
    if PurePosixPath(cwd).name != "source-package":
        raise D0ContractError(f"{context}.cwd is not the emitted package")
    if value["executable"] != expected_executable:
        raise D0ContractError(f"{context}.executable differs")
    if value["environment_sha256"] != environment_sha256:
        raise D0ContractError(f"{context}.environment_sha256 differs")
    _integer(value["duration_ns"], f"{context}.duration_ns")
    started = _timestamp(value["started_utc"], f"{context}.started_utc")
    ended = _timestamp(value["ended_utc"], f"{context}.ended_utc")
    if started > ended or started < attempt_started or ended > attempt_ended:
        raise D0ContractError(f"{context} timestamps escape the attempt")
    if value["exit_status"] is not None:
        _integer(value["exit_status"], f"{context}.exit_status")
    for name in (
        "capture_complete",
        "group_termination_attempted",
        "output_limit_exceeded",
        "timed_out",
    ):
        _boolean(value[name], f"{context}.{name}")
    if value["interruption_signal"] is not None:
        _integer(
            value["interruption_signal"],
            f"{context}.interruption_signal",
            minimum=1,
        )
    _text(value["group_termination_result"], f"{context}.group_termination_result")
    stdout = _decode_stream(
        value["stdout"],
        f"{context}.stdout",
        require_complete=require_success,
    )
    stderr = _decode_stream(
        value["stderr"],
        f"{context}.stderr",
        require_complete=require_success,
    )
    if require_success and (
        value["exit_status"] != 0
        or value["capture_complete"] is not True
        or value["group_termination_attempted"] is not False
        or value["group_termination_result"] != "not-needed"
        or value["interruption_signal"] is not None
        or value["output_limit_exceeded"] is not False
        or value["timed_out"] is not False
    ):
        raise D0ContractError(f"{context} is not a clean successful process")
    validated = dict(value)
    validated["_decoded_stdout"] = stdout
    validated["_decoded_stderr"] = stderr
    return validated


def _validate_processes(
    raw: object,
    *,
    attempt_started: str,
    attempt_ended: str,
    environment_sha256: str,
    repository_root: str,
    require_success: bool,
) -> dict[str, object]:
    value = _object(raw, "processes")
    allowed_prefixes = (
        set(),
        {"version_probe"},
        {"version_probe", "compile"},
    )
    if set(value) not in allowed_prefixes:
        raise D0ContractError("process journal is not an execution prefix")
    if require_success and set(value) != {"version_probe", "compile"}:
        raise D0ContractError("passing process journal is incomplete")
    if "version_probe" in value:
        probe = _validate_process(
            value["version_probe"],
            "processes.version_probe",
            attempt_started=attempt_started,
            attempt_ended=attempt_ended,
            environment_sha256=environment_sha256,
            expected_argv=VERSION_PROBE_ARGV,
            expected_executable=str(
                PurePosixPath(repository_root)
                / CONTROL_BINDINGS["version_probe"]["path"]
            ),
            require_success=require_success or "compile" in value,
        )
        if (require_success or "compile" in value) and (
            probe["_decoded_stdout"] != EXPECTED_VERSION_STDOUT
            or probe["_decoded_stderr"] != b""
        ):
            raise D0ContractError("version probe bytes differ")
    if "compile" in value:
        compile_record = _validate_process(
            value["compile"],
            "processes.compile",
            attempt_started=attempt_started,
            attempt_ended=attempt_ended,
            environment_sha256=environment_sha256,
            expected_argv=COMPILE_ARGV,
            expected_executable=str(CSLC_PATH),
            require_success=require_success,
        )
        if probe["ended_utc"] > compile_record["started_utc"]:
            raise D0ContractError("compiler overlaps or precedes the version probe")
    return value


def _validate_tree(raw: object) -> dict[str, object]:
    value = _object(raw, "worker_evidence.tree")
    _keys(
        value,
        {
            "complete_tree_sha256",
            "directories",
            "entry_count",
            "file_tree_sha256",
            "files",
            "root_mode_octal",
            "total_bytes",
        },
        "worker_evidence.tree",
    )
    _mode(value["root_mode_octal"], "worker_evidence.tree.root_mode_octal")
    directories = _array(
        value["directories"],
        "worker_evidence.tree.directories",
    )
    directory_paths: list[str] = []
    for index, raw_directory in enumerate(directories):
        directory = _object(
            raw_directory,
            f"worker_evidence.tree.directories[{index}]",
        )
        _keys(
            directory,
            {"mode_octal", "path"},
            f"worker_evidence.tree.directories[{index}]",
        )
        _mode(
            directory["mode_octal"],
            f"worker_evidence.tree.directories[{index}].mode_octal",
        )
        directory_paths.append(
            _safe_relative(
                directory["path"],
                f"worker_evidence.tree.directories[{index}].path",
            )
        )
    if directory_paths != sorted(set(directory_paths)):
        raise D0ContractError("worker tree directories are not unique/sorted")
    files = _array(value["files"], "worker_evidence.tree.files")
    file_paths: list[str] = []
    total = 0
    file_identity: list[dict[str, object]] = []
    for index, raw_file in enumerate(files):
        record = _object(
            raw_file,
            f"worker_evidence.tree.files[{index}]",
        )
        _keys(
            record,
            {"mode_octal", "path", "sha256", "size_bytes"},
            f"worker_evidence.tree.files[{index}]",
        )
        _mode(
            record["mode_octal"],
            f"worker_evidence.tree.files[{index}].mode_octal",
        )
        path = _safe_relative(
            record["path"],
            f"worker_evidence.tree.files[{index}].path",
        )
        _hex(
            record["sha256"],
            f"worker_evidence.tree.files[{index}].sha256",
        )
        size = _integer(
            record["size_bytes"],
            f"worker_evidence.tree.files[{index}].size_bytes",
            maximum=MAX_TREE_BYTES,
        )
        total += size
        file_paths.append(path)
        file_identity.append(
            {"path": path, "sha256": record["sha256"], "size_bytes": size}
        )
    if file_paths != sorted(set(file_paths)) or not file_paths:
        raise D0ContractError("worker tree files are not unique/sorted")
    if total != value["total_bytes"]:
        raise D0ContractError("worker tree byte total differs")
    _integer(
        value["total_bytes"],
        "worker_evidence.tree.total_bytes",
        maximum=MAX_TREE_BYTES,
    )
    entry_count = _integer(
        value["entry_count"],
        "worker_evidence.tree.entry_count",
        minimum=len(files) + len(directories),
        maximum=MAX_TREE_ENTRIES,
    )
    if entry_count < len(files) + len(directories):
        raise D0ContractError("worker tree entry count differs")
    if (
        value["file_tree_sha256"]
        != hashlib.sha256(canonical_json_bytes(file_identity)).hexdigest()
    ):
        raise D0ContractError("worker file-tree digest differs")
    complete_identity = {
        "directories": directories,
        "files": files,
        "root_mode_octal": value["root_mode_octal"],
    }
    if (
        value["complete_tree_sha256"]
        != hashlib.sha256(canonical_json_bytes(complete_identity)).hexdigest()
    ):
        raise D0ContractError("worker complete-tree digest differs")
    return value


def _decode_json_evidence(
    raw: object,
    context: str,
) -> tuple[dict[str, object], bytes, dict[str, object]]:
    value = _object(raw, context)
    _keys(
        value,
        {"bytes_base64", "path", "sha256", "size_bytes"},
        context,
    )
    _under(value["path"], CAMPAIGN_ROOT, f"{context}.path")
    encoded = _text(value["bytes_base64"], f"{context}.bytes_base64")
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError) as error:
        raise D0ContractError(f"{context} base64 is invalid") from error
    if base64.b64encode(payload).decode("ascii") != encoded:
        raise D0ContractError(f"{context} base64 is not canonical")
    if (
        len(payload) != value["size_bytes"]
        or len(payload) > MAX_EMBEDDED_JSON_BYTES
        or hashlib.sha256(payload).hexdigest() != value["sha256"]
    ):
        raise D0ContractError(f"{context} byte identity differs")
    parsed = _load_canonical_object(
        payload,
        context=context,
        maximum_bytes=MAX_EMBEDDED_JSON_BYTES,
    )
    return value, payload, parsed


def _process_projection(value: dict[str, object]) -> dict[str, object]:
    return {
        name: value[name]
        for name in (
            "capture_complete",
            "duration_ns",
            "ended_utc",
            "exit_status",
            "group_termination_attempted",
            "group_termination_result",
            "output_limit_exceeded",
            "started_utc",
            "stderr",
            "stdout",
            "timed_out",
        )
    }


_WORKER_IDENTITY_KEYS = {
    "available",
    "device",
    "error",
    "inode",
    "mtime_ns",
    "sha256",
    "size_bytes",
}


def _validate_worker_identity(
    raw: object,
    context: str,
    *,
    expected_sha256: str,
    expected_size_bytes: int,
) -> dict[str, object]:
    value = _object(raw, context)
    _keys(value, _WORKER_IDENTITY_KEYS, context)
    if (
        _boolean(value["available"], f"{context}.available") is not True
        or value["error"] is not None
    ):
        raise D0ContractError(f"{context} is unavailable")
    for name in ("device", "inode", "mtime_ns", "size_bytes"):
        _integer(value[name], f"{context}.{name}")
    _hex(value["sha256"], f"{context}.sha256")
    if value["sha256"] != expected_sha256 or value["size_bytes"] != expected_size_bytes:
        raise D0ContractError(f"{context} identity differs")
    return value


def _failed_worker_source_records(raw: object) -> list[dict[str, object]]:
    values = _array(raw, "embedded worker receipt.source.files")
    records: list[dict[str, object]] = []
    paths: list[str] = []
    for index, raw_record in enumerate(values):
        context = f"embedded worker receipt.source.files[{index}]"
        record = _object(raw_record, context)
        _keys(record, {"path", "sha256", "size_bytes"}, context)
        path = _safe_relative(record["path"], f"{context}.path")
        digest = _hex(record["sha256"], f"{context}.sha256")
        size = _integer(record["size_bytes"], f"{context}.size_bytes")
        paths.append(path)
        records.append({"path": path, "sha256": digest, "size_bytes": size})
    if paths != sorted(set(paths)):
        raise D0ContractError(
            "embedded worker source files are not safe, unique, and path-sorted"
        )
    return records


def _validate_failed_worker_source(raw: object) -> dict[str, object]:
    value = _object(raw, "embedded worker receipt.source")
    _keys(
        value,
        {
            "closure_sha256",
            "device_program_sha256",
            "files",
            "image_sha256",
            "package_bytes",
            "package_manifest_sha256",
            "package_tree_sha256",
        },
        "embedded worker receipt.source",
    )
    for name in (
        "closure_sha256",
        "device_program_sha256",
        "image_sha256",
        "package_manifest_sha256",
        "package_tree_sha256",
    ):
        _hex(value[name], f"embedded worker receipt.source.{name}")
    records = _failed_worker_source_records(value["files"])
    if (
        value["closure_sha256"]
        != hashlib.sha256(canonical_json_bytes(records)).hexdigest()
    ):
        raise D0ContractError("embedded worker source closure binding differs")
    _integer(
        value["package_bytes"],
        "embedded worker receipt.source.package_bytes",
        maximum=WORKER_MAX_TREE_BYTES,
    )
    return value


def _validate_failed_worker_package(
    source: dict[str, object],
    *,
    tree: dict[str, object],
) -> None:
    prefix = "source-package/"
    output_prefix = "source-package/out/"
    records: list[dict[str, object]] = []
    paths: list[str] = []
    for item in tree["files"]:
        full_path = str(item["path"])
        if not full_path.startswith(prefix) or full_path.startswith(output_prefix):
            continue
        path = _safe_relative(
            full_path[len(prefix) :],
            "worker_evidence.tree static source-package path",
        )
        paths.append(path)
        records.append(
            {
                "path": path,
                "sha256": item["sha256"],
                "size_bytes": item["size_bytes"],
            }
        )
    if paths != sorted(set(paths)):
        raise D0ContractError(
            "retained static source-package files are not unique/path-sorted"
        )
    manifests = [item for item in records if item["path"] == "manifest.json"]
    if (
        source["package_tree_sha256"]
        != hashlib.sha256(canonical_json_bytes(records)).hexdigest()
        or source["package_bytes"] != sum(int(item["size_bytes"]) for item in records)
        or len(manifests) != 1
        or source["package_manifest_sha256"] != manifests[0]["sha256"]
    ):
        raise D0ContractError(
            "embedded worker source-package claims/tree binding differs"
        )


def _validate_failed_worker_compiler(
    raw: object,
    *,
    processes: dict[str, object],
    repository_root: str,
) -> None:
    compiler = _object(raw, "embedded worker receipt.compiler")
    _keys(
        compiler,
        {"compile_launcher", "version_probe"},
        "embedded worker receipt.compiler",
    )
    launcher = _object(
        compiler["compile_launcher"],
        "embedded worker receipt.compiler.compile_launcher",
    )
    _keys(
        launcher,
        {
            "identity_after_compile",
            "identity_after_probe",
            "identity_before",
            "requested_path",
            "resolved_path",
        },
        "embedded worker receipt.compiler.compile_launcher",
    )
    launcher_identities = [
        _validate_worker_identity(
            launcher[name],
            f"embedded worker receipt.compiler.compile_launcher.{name}",
            expected_sha256=CSLC_SHA256,
            expected_size_bytes=CSLC_SIZE_BYTES,
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    ]
    if (
        launcher["requested_path"] != str(CSLC_PATH)
        or launcher["resolved_path"] != str(CSLC_PATH)
        or launcher_identities[0] != launcher_identities[1]
        or launcher_identities[0] != launcher_identities[2]
    ):
        raise D0ContractError("embedded compile-launcher identity differs")

    probe = _object(
        compiler["version_probe"],
        "embedded worker receipt.compiler.version_probe",
    )
    _keys(
        probe,
        {
            "host_launcher_argv",
            "identity_after_compile",
            "identity_after_probe",
            "identity_before",
            "internal_target_path",
            "process",
            "requested_path",
            "resolved_path",
            "target_argv",
        },
        "embedded worker receipt.compiler.version_probe",
    )
    probe_identities = [
        _validate_worker_identity(
            probe[name],
            f"embedded worker receipt.compiler.version_probe.{name}",
            expected_sha256=str(VERSION_PROBE_SHA256),
            expected_size_bytes=int(VERSION_PROBE_SIZE_BYTES),
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    ]
    expected_probe_path = str(
        PurePosixPath(repository_root) / CONTROL_BINDINGS["version_probe"]["path"]
    )
    if (
        probe["host_launcher_argv"] != VERSION_PROBE_ARGV
        or probe["requested_path"] != expected_probe_path
        or probe["resolved_path"] != expected_probe_path
        or probe["internal_target_path"] != str(IN_SIF_CSLC_DRIVER_PATH)
        or probe["target_argv"] != [str(IN_SIF_CSLC_DRIVER_PATH), "--version"]
        or probe_identities[0] != probe_identities[1]
        or probe_identities[0] != probe_identities[2]
        or probe["process"] != _process_projection(processes["version_probe"])
    ):
        raise D0ContractError("embedded version-probe identity differs")


def _failed_worker_output_records(raw: object) -> list[dict[str, object]]:
    values = _array(raw, "embedded worker receipt.compiled_output.files")
    records: list[dict[str, object]] = []
    paths: list[str] = []
    for index, raw_record in enumerate(values):
        context = f"embedded worker receipt.compiled_output.files[{index}]"
        record = _object(raw_record, context)
        _keys(record, {"path", "sha256", "size_bytes"}, context)
        path = _safe_relative(record["path"], f"{context}.path")
        digest = _hex(record["sha256"], f"{context}.sha256")
        size = _integer(
            record["size_bytes"],
            f"{context}.size_bytes",
            maximum=WORKER_MAX_TREE_BYTES,
        )
        paths.append(path)
        records.append({"path": path, "sha256": digest, "size_bytes": size})
    if paths != sorted(set(paths)):
        raise D0ContractError("embedded worker output files are not unique/sorted")
    return records


def _validate_failed_worker_output(
    raw: object,
    *,
    tree: dict[str, object],
) -> None:
    output = _object(raw, "embedded worker receipt.compiled_output")
    _keys(
        output,
        {
            "exists",
            "files",
            "integrity_error",
            "relative_root",
            "total_bytes",
            "tree_sha256",
            "valid",
        },
        "embedded worker receipt.compiled_output",
    )
    if (
        output["exists"] is not True
        or output["valid"] is not True
        or output["integrity_error"] is not None
        or output["relative_root"] != "source-package/out"
        or "source-package/out"
        not in {str(item["path"]) for item in tree["directories"]}
    ):
        raise D0ContractError("embedded failed-compile output status differs")
    claims = _failed_worker_output_records(output["files"])
    _integer(
        output["total_bytes"],
        "embedded worker receipt.compiled_output.total_bytes",
        maximum=WORKER_MAX_TREE_BYTES,
    )
    _hex(output["tree_sha256"], "embedded worker receipt.compiled_output.tree_sha256")
    prefix = "source-package/out/"
    observed = [
        {
            "path": str(item["path"])[len(prefix) :],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in tree["files"]
        if str(item["path"]).startswith(prefix)
    ]
    total_bytes = sum(int(item["size_bytes"]) for item in observed)
    if (
        claims != observed
        or output["total_bytes"] != total_bytes
        or output["tree_sha256"]
        != hashlib.sha256(canonical_json_bytes(claims)).hexdigest()
    ):
        raise D0ContractError("failed-compile output/tree binding differs")


def _validate_retained_compile_failure(
    raw: object,
    *,
    processes: dict[str, object],
    repository_root: str,
) -> None:
    if set(processes) != {"compile", "version_probe"}:
        raise D0ContractError("retained compile failure process journal is incomplete")
    expected_worker_root = CAMPAIGN_ROOT / "worker" / "compile"
    expected_cwd = str(expected_worker_root / "source-package")
    if any(
        processes[name]["cwd"] != expected_cwd for name in ("version_probe", "compile")
    ):
        raise D0ContractError("retained compile failure process cwd differs")
    compile_process = processes["compile"]
    if (
        type(compile_process["exit_status"]) is not int
        or compile_process["exit_status"] <= 0
        or compile_process["capture_complete"] is not True
        or compile_process["group_termination_attempted"] is not False
        or compile_process["group_termination_result"] != "not-needed"
        or compile_process["interruption_signal"] is not None
        or compile_process["output_limit_exceeded"] is not False
        or compile_process["timed_out"] is not False
    ):
        raise D0ContractError("compiler is not a clean retained failure")
    _decode_stream(
        compile_process["stdout"],
        "processes.compile.stdout",
        require_complete=True,
    )
    _decode_stream(
        compile_process["stderr"],
        "processes.compile.stderr",
        require_complete=True,
    )

    evidence = _object(raw, "worker_evidence")
    _keys(evidence, {"importer", "raw_receipt", "tree"}, "worker_evidence")
    if evidence["importer"] is not None:
        raise D0ContractError("retained compile failure importer is not null")
    raw_record, _, receipt = _decode_json_evidence(
        evidence["raw_receipt"],
        "worker_evidence.raw_receipt",
    )
    expected_raw_path = str(expected_worker_root / "development-compile-receipt.json")
    if raw_record["path"] != expected_raw_path:
        raise D0ContractError("retained compile failure raw-receipt path differs")
    tree = _validate_tree(evidence["tree"])
    top_files = {
        str(item["path"]) for item in tree["files"] if "/" not in str(item["path"])
    }
    top_directories = {
        str(item["path"])
        for item in tree["directories"]
        if "/" not in str(item["path"])
    }
    if top_files != {"development-compile-receipt.json"} or top_directories != {
        "source-package"
    }:
        raise D0ContractError("retained compile failure tree boundary differs")
    matching = [
        item
        for item in tree["files"]
        if item["path"] == "development-compile-receipt.json"
    ]
    if (
        len(matching) != 1
        or matching[0]["mode_octal"] != "0600"
        or matching[0]["sha256"] != raw_record["sha256"]
        or matching[0]["size_bytes"] != raw_record["size_bytes"]
    ):
        raise D0ContractError("retained failure tree/raw receipt binding differs")
    _keys(
        receipt,
        {
            "compiled_output",
            "compiler",
            "host",
            "integrity",
            "invocation",
            "outcome",
            "receipt_schema",
            "receipt_version",
            "source",
            "trust",
            "wrapper",
        },
        "embedded worker receipt",
    )
    if (
        receipt["receipt_schema"] != WORKER_RECEIPT_SCHEMA
        or receipt["receipt_version"] != WORKER_RECEIPT_VERSION
        or receipt["outcome"] != "compile-failed"
        or receipt["trust"] != WORKER_TRUST
    ):
        raise D0ContractError("embedded failed worker receipt boundary differs")
    expected_worker = CONTROL_BINDINGS["worker"]
    if receipt["wrapper"] != {
        "path": expected_worker["path"],
        "sha256": expected_worker["sha256"],
        "size_bytes": expected_worker["size_bytes"],
    }:
        raise D0ContractError("embedded failed worker wrapper binding differs")
    invocation = _object(
        receipt["invocation"],
        "embedded worker receipt.invocation",
    )
    _keys(
        invocation,
        {"argv", "limits", "process", "shell", "working_directory"},
        "embedded worker receipt.invocation",
    )
    if (
        invocation["argv"] != COMPILE_ARGV
        or invocation["limits"] != WORKER_INVOCATION_LIMITS
        or invocation["shell"] is not False
        or invocation["working_directory"] != "source-package"
        or invocation["process"] != _process_projection(compile_process)
    ):
        raise D0ContractError("embedded failed worker invocation differs")
    _validate_failed_worker_compiler(
        receipt["compiler"],
        processes=processes,
        repository_root=repository_root,
    )
    _object(receipt["host"], "embedded worker receipt.host")
    source = _validate_failed_worker_source(receipt["source"])
    integrity = _object(receipt["integrity"], "embedded worker receipt.integrity")
    _keys(
        integrity,
        {
            "compiler_unchanged",
            "compiler_version_probe_unchanged",
            "package_integrity_error",
            "package_tree_sha256_after",
            "source_closure_sha256_after",
            "source_package_unchanged",
            "source_unchanged",
        },
        "embedded worker receipt.integrity",
    )
    if (
        integrity["compiler_unchanged"] is not True
        or integrity["compiler_version_probe_unchanged"] is not True
        or integrity["source_unchanged"] is not True
        or integrity["source_package_unchanged"] is not True
        or integrity["package_integrity_error"] is not None
        or integrity["source_closure_sha256_after"] != source["closure_sha256"]
        or integrity["package_tree_sha256_after"] != source["package_tree_sha256"]
    ):
        raise D0ContractError(
            "embedded worker compiler/source/package integrity differs"
        )
    _validate_failed_worker_package(source, tree=tree)
    _validate_failed_worker_output(receipt["compiled_output"], tree=tree)


def _validate_worker_evidence(
    raw: object,
    *,
    processes: dict[str, object],
    repository_root: str,
) -> None:
    value = _object(raw, "worker_evidence")
    _keys(value, {"importer", "raw_receipt", "tree"}, "worker_evidence")
    raw_record, raw_payload, receipt = _decode_json_evidence(
        value["raw_receipt"],
        "worker_evidence.raw_receipt",
    )
    tree = _validate_tree(value["tree"])
    receipt_tree_records = [
        record
        for record in tree["files"]
        if record["path"] == "development-compile-receipt.json"
    ]
    if len(receipt_tree_records) != 1:
        raise D0ContractError("worker tree omits the raw receipt")
    tree_receipt = receipt_tree_records[0]
    if (
        tree_receipt["sha256"] != raw_record["sha256"]
        or tree_receipt["size_bytes"] != raw_record["size_bytes"]
    ):
        raise D0ContractError("worker tree/raw receipt binding differs")
    _keys(
        receipt,
        {
            "compiled_output",
            "compiler",
            "host",
            "integrity",
            "invocation",
            "outcome",
            "receipt_schema",
            "receipt_version",
            "source",
            "trust",
            "wrapper",
        },
        "embedded worker receipt",
    )
    if (
        receipt["receipt_schema"] != WORKER_RECEIPT_SCHEMA
        or receipt["receipt_version"] != WORKER_RECEIPT_VERSION
        or receipt["outcome"] != "compile-succeeded-development-only"
        or receipt["trust"] != WORKER_TRUST
    ):
        raise D0ContractError("embedded worker receipt boundary differs")
    wrapper = _object(receipt["wrapper"], "embedded worker receipt.wrapper")
    _keys(
        wrapper,
        {"path", "sha256", "size_bytes"},
        "embedded worker receipt.wrapper",
    )
    expected_worker = CONTROL_BINDINGS["worker"]
    if (
        wrapper["path"] != expected_worker["path"]
        or wrapper["sha256"] != expected_worker["sha256"]
        or wrapper["size_bytes"] != expected_worker["size_bytes"]
    ):
        raise D0ContractError("embedded worker wrapper binding differs")
    invocation = _object(
        receipt["invocation"],
        "embedded worker receipt.invocation",
    )
    _keys(
        invocation,
        {"argv", "limits", "process", "shell", "working_directory"},
        "embedded worker receipt.invocation",
    )
    if (
        invocation["argv"] != COMPILE_ARGV
        or invocation["shell"] is not False
        or invocation["working_directory"] != "source-package"
    ):
        raise D0ContractError("embedded worker invocation differs")
    if _process_projection(processes["compile"]) != invocation["process"]:
        raise D0ContractError("compile process/raw receipt binding differs")
    compiler = _object(receipt["compiler"], "embedded worker receipt.compiler")
    if set(compiler) != {"compile_launcher", "version_probe"}:
        raise D0ContractError("embedded worker compiler fields differ")
    probe = _object(
        compiler["version_probe"],
        "embedded worker receipt.compiler.version_probe",
    )
    if probe.get("host_launcher_argv") != VERSION_PROBE_ARGV:
        raise D0ContractError("embedded worker version-probe argv differs")
    if probe.get("resolved_path") != str(
        PurePosixPath(repository_root) / CONTROL_BINDINGS["version_probe"]["path"]
    ):
        raise D0ContractError("embedded worker version-probe path differs")
    if _process_projection(processes["version_probe"]) != probe.get("process"):
        raise D0ContractError("version process/raw receipt binding differs")
    output = _object(
        receipt["compiled_output"],
        "embedded worker receipt.compiled_output",
    )
    if (
        output.get("exists") is not True
        or output.get("valid") is not True
        or output.get("integrity_error") is not None
        or not isinstance(output.get("files"), list)
        or not output["files"]
    ):
        raise D0ContractError("embedded worker output is not retained success")

    importer_record, _, importer = _decode_json_evidence(
        value["importer"],
        "worker_evidence.importer",
    )
    if importer_record["path"] == raw_record["path"]:
        raise D0ContractError("importer aliases the raw receipt")
    _keys(
        importer,
        {
            "authority",
            "checker_tcb",
            "compiler_fact_import",
            "input_tree",
            "invocation_profile",
            "namespace_custody",
            "observation_bounds",
            "observation_schema",
            "observation_status",
            "observation_version",
            "receipt",
            "source_package",
            "unknown_or_unverified",
        },
        "embedded importer observation",
    )
    if (
        importer["observation_schema"] != IMPORTER_SCHEMA
        or importer["observation_version"] != IMPORTER_VERSION
        or importer["observation_status"] != "partial-development-observation"
        or importer["authority"] != IMPORTER_AUTHORITY
        or importer["input_tree"] != tree
    ):
        raise D0ContractError("embedded importer boundary/tree differs")
    namespace = _object(
        importer["namespace_custody"],
        "embedded importer observation.namespace_custody",
    )
    if (
        namespace.get("content_treated_as_hostile") is not True
        or namespace.get("tree_identity_authoritative") is not False
        or namespace.get("path_race_closed_by_importer") is not False
    ):
        raise D0ContractError("embedded importer hostile boundary differs")
    importer_receipt = _object(
        importer["receipt"],
        "embedded importer observation.receipt",
    )
    receipt_identity = _object(
        importer_receipt.get("receipt_identity"),
        "embedded importer observation.receipt.receipt_identity",
    )
    if receipt_identity != {
        "sha256": hashlib.sha256(raw_payload).hexdigest(),
        "size_bytes": len(raw_payload),
    }:
        raise D0ContractError("importer/raw receipt identity differs")
    if not importer.get("unknown_or_unverified"):
        raise D0ContractError("importer does not retain its unknowns")
    facts = canonical_json_bytes(importer["compiler_fact_import"])
    for forged in (
        b'"execution_eligible":true',
        b'"performance_eligible":true',
        b'"timing_eligible":true',
        b'"wse_launch_authorized":true',
    ):
        if forged in facts:
            raise D0ContractError("hostile compiler facts forge eligibility")


def _validate_verification(raw: object) -> None:
    value = _object(raw, "verification")
    _keys(
        value,
        {
            "attempt_claim_retained",
            "independent_verification_performed_in_receipt",
            "independent_verification_required",
            "receipt_path",
            "receipt_sidecar_path",
            "rerun_forbidden",
            "terminal_receipt_retained",
        },
        "verification",
    )
    if value["receipt_path"] != str(CAMPAIGN_ROOT / RECEIPT_NAME) or value[
        "receipt_sidecar_path"
    ] != str(CAMPAIGN_ROOT / RECEIPT_SIDECAR_NAME):
        raise D0ContractError("terminal receipt paths differ")
    expected_booleans = {
        "attempt_claim_retained": True,
        "independent_verification_performed_in_receipt": False,
        "independent_verification_required": True,
        "rerun_forbidden": True,
        "terminal_receipt_retained": True,
    }
    for name, expected in expected_booleans.items():
        if _boolean(value[name], f"verification.{name}") is not expected:
            raise D0ContractError(f"verification.{name} differs")


def _validate_errors(raw: object) -> list[object]:
    errors = _array(raw, "errors")
    for index, raw_error in enumerate(errors):
        error = _object(raw_error, f"errors[{index}]")
        _keys(error, {"code", "message", "step"}, f"errors[{index}]")
        for name in ("code", "message", "step"):
            _text(error[name], f"errors[{index}].{name}")
    return errors


def _validate_outcome(raw: object) -> tuple[dict[str, object], list[object]]:
    value = _object(raw, "outcome")
    _keys(
        value,
        {
            "compiler_observation_recorded",
            "next_gate",
            "reason_codes",
            "status",
        },
        "outcome",
    )
    if value["next_gate"] != NEXT_GATE:
        raise D0ContractError("outcome next gate differs")
    status = _text(value["status"], "outcome.status")
    if status not in {PASS_STATUS, FAIL_STATUS}:
        raise D0ContractError("outcome status differs")
    _boolean(
        value["compiler_observation_recorded"],
        "outcome.compiler_observation_recorded",
    )
    reasons = _array(value["reason_codes"], "outcome.reason_codes")
    if not all(isinstance(item, str) and item for item in reasons):
        raise D0ContractError("outcome reason codes are invalid")
    return value, reasons


_OPTIONAL_ON_FAILURE = {
    "contract",
    "controls",
    "environment",
    "exclusivity",
    "external_tcb",
    "g1l_evidence",
    "g1s_evidence",
    "host",
    "network",
    "processes",
    "source",
    "worker_evidence",
}


def _validate_complete_sections(
    value: dict[str, object],
    *,
    attempt: dict[str, object],
    require_success: bool,
) -> None:
    source = _validate_source(value["source"])
    repository_root = str(source.pop("_validated_repository_root"))
    contract_record = _validate_contract(
        value["contract"],
        repository_root=repository_root,
    )
    _validate_source_contract_binding(source, contract_record)
    _validate_controls(value["controls"], contract_record=contract_record)
    environment_sha256 = _validate_environment(
        value["environment"],
        repository_root=repository_root,
    )
    _validate_g1s(value["g1s_evidence"])
    _validate_g1l(value["g1l_evidence"])
    _validate_host(value["host"])
    _validate_network(value["network"])
    _validate_external_tcb(
        value["external_tcb"],
        repository_root=repository_root,
    )
    _validate_exclusivity(value["exclusivity"])
    processes = _validate_processes(
        value["processes"],
        attempt_started=str(attempt["started_utc"]),
        attempt_ended=str(attempt["ended_utc"]),
        environment_sha256=environment_sha256,
        repository_root=repository_root,
        require_success=require_success,
    )
    if require_success:
        _validate_worker_evidence(
            value["worker_evidence"],
            processes=processes,
            repository_root=repository_root,
        )
    elif value["worker_evidence"] is not None:
        _validate_retained_compile_failure(
            value["worker_evidence"],
            processes=processes,
            repository_root=repository_root,
        )


def validate_pass_receipt(value: dict[str, object]) -> None:
    """Validate the pass-only D0 invariants for a parsed receipt."""

    outcome, reasons = _validate_outcome(value["outcome"])
    errors = _validate_errors(value["errors"])
    if (
        outcome["status"] != PASS_STATUS
        or outcome["compiler_observation_recorded"] is not True
        or reasons
        or errors
    ):
        raise D0ContractError("passing D0 outcome differs")
    if any(value[name] is None for name in _OPTIONAL_ON_FAILURE):
        raise D0ContractError("passing D0 receipt omits required evidence")
    attempt = _validate_attempt(value["attempt"])
    _validate_complete_sections(
        value,
        attempt=attempt,
        require_success=True,
    )


def validate_failure_receipt(value: dict[str, object]) -> None:
    """Validate a terminal retained failure without granting promotion."""

    outcome, reasons = _validate_outcome(value["outcome"])
    errors = _validate_errors(value["errors"])
    if (
        outcome["status"] != FAIL_STATUS
        or outcome["compiler_observation_recorded"] is not False
        or not reasons
        or not errors
    ):
        raise D0ContractError("failure D0 outcome differs")
    attempt = _validate_attempt(value["attempt"])
    nonnull = {name for name in _OPTIONAL_ON_FAILURE if value[name] is not None}
    if nonnull:
        dependency_order = [
            "source",
            "contract",
            "controls",
            "environment",
            "g1s_evidence",
            "g1l_evidence",
            "host",
            "network",
            "external_tcb",
            "exclusivity",
            "processes",
            "worker_evidence",
        ]
        expected_prefix = set(dependency_order[: len(nonnull)])
        if nonnull != expected_prefix:
            raise D0ContractError(
                "failure evidence is not a complete acquisition prefix"
            )
        if "worker_evidence" in nonnull and "processes" not in nonnull:
            raise D0ContractError("failure worker evidence lacks processes")
        if "source" in nonnull:
            source = _validate_source(value["source"])
            repository_root = str(source.pop("_validated_repository_root"))
            contract_record: dict[str, object] | None = None
            if "contract" in nonnull:
                contract_record = _validate_contract(
                    value["contract"],
                    repository_root=repository_root,
                )
                _validate_source_contract_binding(
                    source,
                    contract_record,
                )
            if "controls" in nonnull:
                assert contract_record is not None
                _validate_controls(
                    value["controls"],
                    contract_record=contract_record,
                )
            environment_sha256: str | None = None
            processes: dict[str, object] | None = None
            if "environment" in nonnull:
                environment_sha256 = _validate_environment(
                    value["environment"],
                    repository_root=repository_root,
                )
            if "g1s_evidence" in nonnull:
                _validate_g1s(value["g1s_evidence"])
            if "g1l_evidence" in nonnull:
                _validate_g1l(value["g1l_evidence"])
            if "host" in nonnull:
                _validate_host(value["host"])
            if "network" in nonnull:
                _validate_network(value["network"])
            if "external_tcb" in nonnull:
                _validate_external_tcb(
                    value["external_tcb"],
                    repository_root=repository_root,
                )
            if "exclusivity" in nonnull:
                _validate_exclusivity(value["exclusivity"])
            if "processes" in nonnull:
                if environment_sha256 is None:
                    raise D0ContractError(
                        "failure processes lack a literal environment"
                    )
                processes = _validate_processes(
                    value["processes"],
                    attempt_started=str(attempt["started_utc"]),
                    attempt_ended=str(attempt["ended_utc"]),
                    environment_sha256=environment_sha256,
                    repository_root=repository_root,
                    require_success=False,
                )
            if "worker_evidence" in nonnull:
                assert processes is not None
                _validate_retained_compile_failure(
                    value["worker_evidence"],
                    processes=processes,
                    repository_root=repository_root,
                )
                if reasons != ["compiler-observation-failed"] or errors != [
                    {
                        "code": "compiler-observation-failed",
                        "message": (
                            "development compiler returned a retained compile failure"
                        ),
                        "step": "worker",
                    }
                ]:
                    raise D0ContractError(
                        "retained compile failure terminal reason differs"
                    )


def validate_receipt(value: dict[str, object]) -> None:
    """Validate every field and the pass-or-retained-failure D0 closure."""

    _keys(
        value,
        {
            "attempt",
            "authority",
            "contract",
            "controls",
            "environment",
            "errors",
            "exclusivity",
            "external_tcb",
            "g1l_evidence",
            "g1s_evidence",
            "host",
            "network",
            "outcome",
            "processes",
            "schema",
            "source",
            "verification",
            "version",
            "worker_evidence",
        },
        "receipt",
    )
    if value["schema"] != RECEIPT_SCHEMA or value["version"] != RECEIPT_VERSION:
        raise D0ContractError("receipt schema/version differs")
    if value["authority"] != AUTHORITY:
        raise D0ContractError("D0 authority closure differs")
    _validate_attempt(value["attempt"])
    _validate_verification(value["verification"])
    outcome = _object(value["outcome"], "outcome")
    status = outcome.get("status")
    if status == PASS_STATUS:
        validate_pass_receipt(value)
    elif status == FAIL_STATUS:
        validate_failure_receipt(value)
    else:
        raise D0ContractError("receipt outcome status differs")
