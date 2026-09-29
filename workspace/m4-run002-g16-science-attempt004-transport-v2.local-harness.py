#!/usr/bin/env python3
"""Offline adversarial harness for the corrected-receipt attempt-004 transport."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
BUILDER = ROOT / "build-m4-run002-g16-science-attempt004-local-v2.py"
SOURCE_TEMPLATE = ROOT / "m4-run002-g16-science-attempt004-driver-v1.template.sh"
SOURCE_DRIVER = ROOT / "m4-run002-g16-science-attempt004-driver-v1.materialized.sh"
AUTH_V1 = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v1.json"
AUTH_V2 = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v2.json"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")
BUILDER_ID = (18_458, "7daf17c8e005c9e6503ad700956c5e6e713768ed384943152aca762c5af5d576")
SOURCE_TEMPLATE_ID = (70_739, "e13040437a365bce26afd09ea0ed9c5eaf8c7f797332fac9366f656f86005982")
SOURCE_DRIVER_ID = (50_151_020, "fcecd56925974a715a9f68ca04a996dddb963aa331c167e21037543a4264303d")
AUTH_V1_ID = (9_008, "5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc")
AUTH_V2_ID = (10_554, "cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db")
TEMPLATE_ID = (70_741, "668196c9da0ed29e41c3e650cb62fb275f558e7ea2cfa8f6ce784bd6fa9f3bef")
DRIVER_ID = (50_153_109, "6b8d74d977329fb4b0282f2f9b63823ce806f2cc87afb454a2487cdfa71e7a28")
CORRECT = b"campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f\ncampaign-v4:d\n"


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT004_TRANSPORT_V2_HARNESS_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def is_read_only(path: Path) -> bool:
    return bool(getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_READONLY)


def stable_read(path: Path, expected: tuple[int, str], *, read_only: bool = False) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    if read_only and not is_read_only(path):
        fail(f"input is not read-only: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    left = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    right = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if left != right or (len(payload), digest(payload)) != expected:
        fail(f"input identity differs: {path}")
    return payload


def strict_json(payload: bytes, label: str) -> dict[str, object]:
    def hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate key: {key}")
            result[key] = value
        return result
    try:
        value = json.loads(payload, object_pairs_hook=hook)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        fail(f"{label} is not strict JSON: {exc}")
    if type(value) is not dict:
        fail(f"{label} is not an object")
    return value


def semantic_digest(record: object) -> str:
    return digest(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8"))


def load_builder():
    spec = importlib.util.spec_from_file_location("attempt004_transport_v2_builder", BUILDER)
    if spec is None or spec.loader is None:
        fail("could not load builder")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate_authorization_independently(v1_payload: bytes, v2_payload: bytes) -> None:
    v1 = strict_json(v1_payload, "v1 authorization")
    v2 = strict_json(v2_payload, "v2 authorization")
    source = v2.get("source")
    if not isinstance(source, dict) or set(source) != {
        "kind", "user_message", "user_message_unicode_characters", "user_message_utf8_bytes",
        "user_message_sha256", "user_message_terminal_newline", "user_message_trailing_ascii_spaces",
        "capture_normalization",
    }:
        fail("v2 authorization source topology differs")
    message = source.get("user_message")
    if not isinstance(message, str):
        fail("v2 owner message is not text")
    encoded = message.encode("utf-8")
    if (len(message), len(encoded), digest(encoded)) != (705, 707, "0703a9b36e383c093e3de9738e6a3d8b8001463856f937494a343e2bc1095f36"):
        fail("v2 owner message identity differs")
    if not message.endswith("execution.  ") or message.endswith("\n") or "transport-driver" in message:
        fail("v2 owner message boundary/content differs")
    if source.get("user_message_unicode_characters") != 705 or source.get("user_message_utf8_bytes") != 707 or source.get("user_message_sha256") != digest(encoded):
        fail("v2 owner message declared identity differs")
    if source.get("user_message_terminal_newline") is not False or source.get("user_message_trailing_ascii_spaces") != 2 or source.get("capture_normalization") != "none; preserves the two trailing ASCII spaces in the raw owner message":
        fail("v2 owner message capture boundary differs")
    if semantic_digest(v2) != "98d73fb590a5f8ad51ff7ecbd46fe7d86e416ebabcd46b5c9ad61490940bfdc1":
        fail("v2 authorization semantic identity differs")
    if v2.get("supersedes") != {
        "path": AUTH_V1.name, "bytes": AUTH_V1_ID[0], "sha256": AUTH_V1_ID[1],
        "semantic_sha256": "46bef255751494f2943fd3a4a372e737479f6987827c3b1412272c255c1149b4",
        "launchable": False,
    }:
        fail("v2 supersession differs")
    correction = v2.get("correction")
    if not isinstance(correction, dict) or correction.get("kind") != "verbatim-owner-message-transcription-correction-only" or correction.get("removed_inserted_text") != "transport-driver " or correction.get("restored_raw_trailing_ascii_spaces") != 2:
        fail("v2 correction differs")
    for key in (
        "authorized_scope_changed", "authorization_grant_changed", "new_transport_authority_granted",
        "new_wrapper_allowance_granted", "remote_action_performed_under_superseded_receipt",
    ):
        if correction.get(key) is not False:
            fail(f"v2 correction authority boundary differs: {key}")
    old_core = dict(v1)
    new_core = dict(v2)
    old_core.pop("source")
    new_core.pop("source")
    new_core.pop("supersedes")
    new_core.pop("correction")
    if old_core != new_core:
        fail("v2 changed non-provenance authorization fields")


def wrapped(payload: bytes) -> bytes:
    encoded = base64.b64encode(payload)
    return b"\n".join(encoded[offset:offset + 76] for offset in range(0, len(encoded), 76))


def validate_exact_delta(builder, source_template: bytes, source_driver: bytes, template: bytes, driver: bytes, v1_auth: bytes, v2_auth: bytes) -> None:
    if (len(template), digest(template)) != TEMPLATE_ID or (len(driver), digest(driver)) != DRIVER_ID:
        fail("derived v2 transport identity differs")
    recovered_template = template.replace(builder.NEW_WRITER, builder.OLD_WRITER, 1).replace(builder.NEW_CONSTANTS, builder.OLD_CONSTANTS, 1)
    if recovered_template != source_template:
        fail("v2 template does not reverse exactly to sealed v1")
    new_line = builder.NEW_WRITER.split(b"\n", 1)[0]
    old_line = builder.OLD_WRITER.split(b"\n", 1)[0]
    if driver.count(wrapped(v2_auth)) != 1:
        fail("v2 current receipt body cardinality differs")
    recovered_driver = driver.replace(wrapped(v2_auth), wrapped(v1_auth), 1).replace(new_line, old_line, 1).replace(builder.NEW_CONSTANTS, builder.OLD_CONSTANTS, 1)
    if recovered_driver != source_driver:
        fail("v2 driver does not reverse exactly to sealed v1")
    mutations = (
        template.replace(builder.NEW_CONSTANTS, builder.NEW_CONSTANTS + b"X", 1),
        template.replace(builder.NEW_WRITER, builder.NEW_WRITER + b"X", 1),
        driver.replace(wrapped(v2_auth), wrapped(v2_auth) + b"X", 1),
    )
    if mutations[0].replace(builder.NEW_WRITER, builder.OLD_WRITER, 1).replace(builder.NEW_CONSTANTS, builder.OLD_CONSTANTS, 1) == source_template:
        fail("constant mutation was accepted")
    if mutations[1].replace(builder.NEW_WRITER, builder.OLD_WRITER, 1).replace(builder.NEW_CONSTANTS, builder.OLD_CONSTANTS, 1) == source_template:
        fail("writer mutation was accepted")
    if mutations[2].replace(wrapped(v2_auth), wrapped(v1_auth), 1).replace(new_line, old_line, 1).replace(builder.NEW_CONSTANTS, builder.OLD_CONSTANTS, 1) == source_driver:
        fail("receipt-body mutation was accepted")


def writer_line(path_expression: str, size: int | str, sha: str, *, variables: bool = False) -> bytes:
    if variables:
        return f'''finally: os.close(fd)' "{path_expression}" "{size}" "{sha}"'''.encode()
    return f'''finally: os.close(fd)' "{path_expression}" '{size}' '{sha}' '''.encode().rstrip()


def validate_payloads_and_writers(builder, template: bytes, driver: bytes, payloads: dict[Path, bytes]) -> None:
    expected = {
        builder.BUNDLE: writer_line("${BUNDLE}", "${BUNDLE_BYTES}", "${BUNDLE_SHA256}", variables=True),
        builder.DATASET / "arrays.npz": writer_line("${ROOT}/${DATASET_REL}/arrays.npz", 1485578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"),
        builder.DATASET / "manifest.json": writer_line("${ROOT}/${DATASET_REL}/manifest.json", 7098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"),
        builder.DATASET / "source-evidence.npz": writer_line("${ROOT}/${DATASET_REL}/source-evidence.npz", 1746382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"),
        builder.GATE_E: writer_line("${ROOT}/${GATE_E_REL}", 30082067, "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"),
        builder.ATTEMPT001_CLOSURE: writer_line("${SCRATCH}/attempt001-failure-closure.json", 4128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284"),
        builder.ATTEMPT002_AUTHORIZATION: writer_line("${SCRATCH}/attempt002-manual-retry-authorization.json", 1418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41"),
        builder.ATTEMPT002_CLOSURE: writer_line("${SCRATCH}/attempt002-failure-closure.json", 5287, "eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32"),
        builder.ATTEMPT003_AUTHORIZATION: writer_line("${SCRATCH}/attempt003-manual-retry-authorization.json", 4965, "b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804"),
        builder.ATTEMPT003_CLOSURE: writer_line("${SCRATCH}/attempt003-failure-closure.json", 10929, "d16bc008f20e198c7d1f8e6d5bbe8e1764e95c1eb6044da6fd2e9a3d359a6e54"),
        builder.ATTEMPT004_AUTHORIZATION: writer_line("${SCRATCH}/manual-retry-authorization.json", 10554, "cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db"),
    }
    if set(expected) != set(builder.PAYLOAD_MARKERS):
        fail("writer-binding key set differs")
    template_lines = template.splitlines()
    materialized_lines = driver.splitlines()
    reconstructed = driver
    for path, marker in builder.PAYLOAD_MARKERS.items():
        positions = [index for index, line in enumerate(template_lines) if line == marker]
        close_marker = marker.replace(b"_PAYLOAD__", b"_BASE64__")
        if len(positions) != 1 or positions[0] == 0 or template_lines[positions[0] - 1] != expected[path] or template_lines[positions[0] + 1] != close_marker:
            fail(f"writer binding differs: {path.name}")
        closes = [index for index, line in enumerate(materialized_lines) if line == close_marker]
        if len(closes) != 1:
            fail(f"materialized closing marker differs: {path.name}")
        index = closes[0] - 1
        body_lines: list[bytes] = []
        while index >= 0 and re.fullmatch(rb"[A-Za-z0-9+/=]+", materialized_lines[index]):
            body_lines.append(materialized_lines[index])
            index -= 1
        body = b"\n".join(reversed(body_lines))
        try:
            decoded = base64.b64decode(b"".join(reversed(body_lines)), validate=True)
        except ValueError as exc:
            fail(f"invalid embedded base64: {path.name}: {exc}")
        if decoded != payloads[path]:
            fail(f"embedded payload differs: {path.name}")
        anchor = body + b"\n" + close_marker
        if reconstructed.count(anchor) != 1:
            fail(f"reverse payload anchor differs: {path.name}")
        reconstructed = reconstructed.replace(anchor, marker + b"\n" + close_marker, 1)
    if reconstructed != template:
        fail("independent reverse materialization differs")


def validate_embedded_python(template: bytes) -> None:
    frames = re.findall(rb"<<'(__RUN002_[A-Z0-9_]+_PY__)'\n(.*?)\n\1(?:\n|$)", template, re.DOTALL)
    expected = {
        b"__RUN002_STATE_DIGEST_PY__", b"__RUN002_ATTEMPT003_GATE_E_READONLY_AUDIT_PY__",
        b"__RUN002_GATE_E_TAR_AUDIT_PY__", b"__RUN002_EVIDENCE_PY__", b"__RUN002_FALLBACK_EVIDENCE_PY__",
    }
    if len(frames) != 5 or {name for name, _ in frames} != expected:
        fail("embedded Python heredoc framing differs")
    for name, source in frames:
        try:
            compile(source.decode("utf-8"), name.decode("ascii"), "exec")
        except (UnicodeDecodeError, SyntaxError) as exc:
            fail(f"embedded Python does not compile: {name!r}: {exc}")


def bash_syntax(payload: bytes, label: str) -> None:
    completed = subprocess.run([str(GIT_BASH), "--noprofile", "--norc", "-n", "-s"], input=payload, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if completed.returncode != 0 or completed.stdout or completed.stderr:
        fail(f"Bash syntax differs ({label}): rc={completed.returncode} stderr={completed.stderr!r}")


def inventory(path: Path) -> bytes:
    completed = subprocess.run(
        [str(GIT_BASH), "--noprofile", "--norc", "-c", "export LC_ALL=C; test \"$LC_ALL\" = C; /usr/bin/find \"$1\" -mindepth 1 -printf '%P:%y\\n' | LC_ALL=C /usr/bin/sort", "attempt004-v2-sort", path.as_posix()],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if completed.returncode != 0 or completed.stderr:
        fail("GNU C-sort regression command failed")
    return completed.stdout


def validate_sort_regression() -> None:
    with tempfile.TemporaryDirectory(prefix="run002-attempt004-v2-sort-") as temporary:
        root = Path(temporary)
        campaign = root / "campaign-v4"
        campaign.mkdir()
        archive = campaign / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
        archive.write_bytes(b"")
        if inventory(root) != CORRECT:
            fail("correct GNU C-sort expectation differs")
        archive.unlink()
        if inventory(root) == CORRECT:
            fail("missing archive accepted")
        archive.mkdir()
        if inventory(root) == CORRECT:
            fail("wrong archive type accepted")
        archive.rmdir()
        archive.write_bytes(b"")
        (root / "extra").write_bytes(b"")
        if inventory(root) == CORRECT:
            fail("extra inventory entry accepted")


def main() -> None:
    stable_read(BUILDER, BUILDER_ID)
    source_template = stable_read(SOURCE_TEMPLATE, SOURCE_TEMPLATE_ID, read_only=True)
    source_driver = stable_read(SOURCE_DRIVER, SOURCE_DRIVER_ID, read_only=True)
    v1_auth = stable_read(AUTH_V1, AUTH_V1_ID, read_only=True)
    v2_auth = stable_read(AUTH_V2, AUTH_V2_ID, read_only=True)
    validate_authorization_independently(v1_auth, v2_auth)
    builder = load_builder()
    inputs = {path: builder.stable_read(path, identity) for path, identity in builder.IDS.items()}
    template = builder.build_template(source_template)
    payloads = {path: inputs[path] for path in builder.PAYLOAD_MARKERS}
    driver = builder.materialize(template, payloads)
    validate_exact_delta(builder, source_template, source_driver, template, driver, v1_auth, v2_auth)
    validate_payloads_and_writers(builder, template, driver, payloads)
    validate_embedded_python(template)
    validate_sort_regression()
    bash_syntax(template, "template")
    bash_syntax(driver, "driver")
    if template.count(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null') != 1 or template.count(b"WRAPPER_INVOCATIONS='1'") != 1:
        fail("wrapper cardinality differs")
    for forbidden in (b"/usr/bin/rm", b"/bin/rm", b"/usr/bin/mv", b"/bin/mv", b"trap ", b"/usr/bin/ssh", b"/usr/bin/scp", b"/usr/bin/rsync", b"/usr/bin/curl", b"/usr/bin/wget"):
        if forbidden in template:
            fail(f"forbidden cleanup/network surface exists: {forbidden!r}")
    print(
        "RUN002_ATTEMPT004_TRANSPORT_V2_HARNESS_PASS "
        f"builder={BUILDER_ID[0]}:{BUILDER_ID[1]} template={len(template)}:{digest(template)} "
        f"driver={len(driver)}:{digest(driver)} payloads=11 writer_bindings=11 delta_exact=true "
        "mutations_rejected=3 quote_exact=true embedded_python=5 bash_syntax=true gnu_c_sort=true "
        "one_wrapper=true no_retry_cleanup_network=true"
    )


if __name__ == "__main__":
    main()
