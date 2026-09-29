#!/usr/bin/env python3
"""Build the immutable, offline-only M4 Run003 preactivation package."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import tarfile
from typing import NamedTuple


GOVERNANCE_COMMIT = "ee74a8e959ccf388c71ceaf0d1c0242b3cd40ef2"
SOURCE_COMMIT = "0090e7e9ee160f5043a8736be4e5d71e0b3ed7cc"
BRANCH = "agent/m4-sparse-multicast-v2"
PACKAGE_SCHEMA = "waferqeq.m4-run003-q-package-manifest.v1"
HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent
REPOSITORY = WORKSPACE / "wafer-qeq-m4"
BUNDLE = HERE / "wafer-qeq-run003-governance-ee74a8e959cc-v2r2.bundle"
PACKAGE = HERE / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r2.tar"
GIT_EXE = Path(r"C:\Program Files\Git\cmd\git.exe")
GIT_EXE_BYTES = 46_480
GIT_EXE_SHA256 = "da240fe9bc24895b3e04150a4990b8a6ff329ecabcd8f19684c2cc310da5ef3f"


class BuildError(RuntimeError):
    pass


class Input(NamedTuple):
    archive_path: str
    source: Path
    mode: int
    expected_bytes: int | None = None
    expected_sha256: str | None = None


def fail(message: str) -> None:
    raise BuildError(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def strict_json(payload: bytes, *, label: str) -> dict[str, object]:
    def reject_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                fail(f"duplicate JSON key in {label}: {key}")
            result[key] = value
        return result

    def reject_constant(value: str) -> None:
        fail(f"non-finite JSON constant in {label}: {value}")

    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=reject_duplicates,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BuildError(f"{label} is not strict ASCII JSON") from exc
    if type(value) is not dict or canonical(value) != payload:
        fail(f"{label} is not a canonical JSON object")
    return value


def stable_bytes(path: Path, *, label: str, expected_nlink: int = 1) -> bytes:
    before = path.lstat()
    if (
        path.is_symlink()
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != expected_nlink
    ):
        fail(f"{label} regular-file/link identity differs: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    if tuple(getattr(before, field) for field in fields) != tuple(
        getattr(after, field) for field in fields
    ):
        fail(f"{label} changed while read: {path}")
    if len(payload) != before.st_size:
        fail(f"{label} byte count changed while read: {path}")
    return payload


def git(*arguments: str, text: bool = True) -> str | bytes:
    environment = {
        "HOME": str(HERE / "nonexistent-home"),
        "PATH": (
            r"C:\Windows\System32;C:\Program Files\Git\cmd;"
            r"C:\Program Files\Git\mingw64\bin;C:\Program Files\Git\usr\bin"
        ),
        "LC_ALL": "C",
        "LANG": "C",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_PAGER": "cat",
    }
    command = [
        str(GIT_EXE),
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.untrackedCache=false",
        "-c",
        "pack.threads=1",
        *arguments,
    ]
    try:
        payload = subprocess.check_output(
            command, cwd=REPOSITORY, env=environment, stderr=subprocess.DEVNULL
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise BuildError(f"Git command failed: {' '.join(arguments)}") from exc
    if not text:
        return payload
    try:
        return payload.decode("utf-8", errors="strict").strip()
    except UnicodeDecodeError as exc:
        raise BuildError("Git output is not UTF-8") from exc


def verify_repository() -> None:
    git_executable = stable_bytes(
        GIT_EXE, label="fixed Git executable", expected_nlink=2
    )
    if len(git_executable) != GIT_EXE_BYTES or sha256(git_executable) != GIT_EXE_SHA256:
        fail("fixed Git executable identity differs")
    if git("rev-parse", "HEAD^{commit}") != GOVERNANCE_COMMIT:
        fail("repository HEAD differs from sealed governance commit")
    if git("branch", "--show-current") != BRANCH:
        fail("repository branch differs")
    if git("status", "--porcelain=v1", "--untracked-files=all"):
        fail("repository worktree is not clean")
    if git("rev-parse", f"{GOVERNANCE_COMMIT}^") != SOURCE_COMMIT:
        fail("governance commit is not an immediate child of the frozen source commit")
    if git("rev-list", "--parents", "-n", "1", GOVERNANCE_COMMIT).split() != [
        GOVERNANCE_COMMIT,
        SOURCE_COMMIT,
    ]:
        fail("governance commit parent cardinality differs")


def verify_bundle(bundle_payload: bytes) -> None:
    expected_ref = f"{GOVERNANCE_COMMIT} refs/heads/{BRANCH}"
    header, separator, pack = bundle_payload.partition(b"\n\n")
    lines = header.splitlines()
    if (
        separator != b"\n\n"
        or not pack.startswith(b"PACK")
        or lines != [b"# v2 git bundle", expected_ref.encode("ascii")]
    ):
        fail("governance bundle header/ref or complete-history topology differs")
    # A prerequisite line starts with '-'; exact two-line header above proves
    # this is a complete, not incremental/thin, bundle.
    git("bundle", "verify", str(BUNDLE))
    if git("bundle", "list-heads", str(BUNDLE)) != expected_ref:
        fail("governance bundle advertised head differs")


def render_bundle() -> bytes:
    payload = git("bundle", "create", "-", f"refs/heads/{BRANCH}", text=False)
    if type(payload) is not bytes or not payload.startswith(b"# v2 git bundle\n"):
        fail("rendered governance bundle header differs")
    return payload


def inputs() -> list[Input]:
    dataset = REPOSITORY / "data/generated/lammps-reaxff-cho105-exact-v1"
    return [
        Input("governance.bundle", BUNDLE, 0o400),
        Input("scripts/run003_q_qualify_v2r2.sh", HERE / "run003_q_qualify_v2r2.sh", 0o400),
        Input("scripts/run003_q_container_probe_v2r2.py", HERE / "run003_q_container_probe_v2r2.py", 0o400),
        Input("scripts/run003_q_record_builder_v2r2.py", HERE / "run003_q_record_builder_v2r2.py", 0o400),
        Input("scripts/run003_q_artifact_tools_v2r2.py", HERE / "run003_q_artifact_tools_v2r2.py", 0o400),
        Input(
            "overlay/data/manifest.json",
            dataset / "manifest.json",
            0o400,
            7098,
            "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b",
        ),
        Input(
            "overlay/data/arrays.npz",
            dataset / "arrays.npz",
            0o400,
            1485578,
            "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83",
        ),
        Input(
            "overlay/data/source-evidence.npz",
            dataset / "source-evidence.npz",
            0o400,
            1746382,
            "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74",
        ),
        Input(
            "overlay/gate-e/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz",
            REPOSITORY / "evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz",
            0o400,
            30082067,
            "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f",
        ),
        Input(
            "overlay/external/wafer-qeq-m4-run-001-compile-failure-478a8079.tar",
            WORKSPACE / "wafer-qeq-m4-run-001-compile-failure-478a8079.tar",
            0o400,
            133120,
            "e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3",
        ),
        Input(
            "overlay/external/m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json",
            WORKSPACE / "m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json",
            0o400,
            8029,
            "1b3db93cce02fc167ee6346a5b14c4d3bbc483320e41971fcc3f52057dc0c281",
        ),
        Input(
            "overlay/external/verify_m4_run002_g16_science_attempt004_failure_closure_v1.py",
            WORKSPACE / "verify_m4_run002_g16_science_attempt004_failure_closure_v1.py",
            0o400,
            16667,
            "8d15ea5476a1dcd1bba8fb807bbc13c30338ce4e8fd17ea8df3840bb8e7e6430",
        ),
        Input(
            "overlay/external/m4-run002-g16-science-attempt004-evidence-v2.tar.gz",
            WORKSPACE / "m4-run002-g16-science-attempt004-evidence-v2.tar.gz",
            0o400,
            56867,
            "597ef73b2622f21046141893bc6205234373987ced3d8049894a06b37f9b7346",
        ),
    ]


def tar_info(name: str, payload: bytes, mode: int, *, kind: bytes = tarfile.REGTYPE) -> tarfile.TarInfo:
    info = tarfile.TarInfo(name)
    info.type = kind
    info.size = 0 if kind == tarfile.DIRTYPE else len(payload)
    info.mode = mode
    info.uid = 0
    info.gid = 0
    info.uname = ""
    info.gname = ""
    info.mtime = 0
    return info


def collect_sources(bundle_payload: bytes) -> tuple[list[tuple[Input, bytes]], bytes, list[dict[str, object]]]:
    source_payloads: list[tuple[Input, bytes]] = []
    records: list[dict[str, object]] = []
    for item in inputs():
        payload = bundle_payload if item.source == BUNDLE else stable_bytes(
            item.source, label=f"package input {item.archive_path}"
        )
        digest = sha256(payload)
        if item.expected_bytes is not None and len(payload) != item.expected_bytes:
            fail(f"frozen byte count differs: {item.archive_path}")
        if item.expected_sha256 is not None and digest != item.expected_sha256:
            fail(f"frozen SHA-256 differs: {item.archive_path}")
        source_payloads.append((item, payload))
        records.append(
            {
                "bytes": len(payload),
                "mode": f"{item.mode:04o}",
                "path": item.archive_path,
                "sha256": digest,
            }
        )
    records.sort(key=lambda record: str(record["path"]))
    manifest = canonical(
        {
            "governance_commit": GOVERNANCE_COMMIT,
            "members": records,
            "schema": PACKAGE_SCHEMA,
            "status": "sealed-offline-package",
            "version": 1,
        }
    )
    return source_payloads, manifest, records


def package_directories(records: list[dict[str, object]]) -> list[str]:
    directories = {"payload"}
    for record in records:
        path = PurePosixPath("payload") / str(record["path"])
        directories.update(
            parent.as_posix() for parent in path.parents if parent.as_posix() != "."
        )
    return sorted(directories, key=lambda value: (value.count("/"), value))


def render_package(
    source_payloads: list[tuple[Input, bytes]], manifest: bytes, records: list[dict[str, object]]
) -> bytes:
    memory = io.BytesIO()
    with tarfile.open(fileobj=memory, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for directory in package_directories(records):
            archive.addfile(tar_info(f"{directory}/", b"", 0o700, kind=tarfile.DIRTYPE))
        archive.addfile(
            tar_info("payload/package-manifest.json", manifest, 0o400), io.BytesIO(manifest)
        )
        for item, payload in sorted(source_payloads, key=lambda pair: pair[0].archive_path):
            archive.addfile(
                tar_info(f"payload/{item.archive_path}", payload, item.mode), io.BytesIO(payload)
            )
    return memory.getvalue()


def write_new(path: Path, payload: bytes) -> None:
    with path.open("xb") as output:
        view = memoryview(payload)
        while view:
            written = output.write(view)
            if written is None or written <= 0:
                fail(f"short write: {path}")
            view = view[written:]
        output.flush()
        os.fsync(output.fileno())


def inspect_package(
    package_payload: bytes,
    source_payloads: list[tuple[Input, bytes]],
    expected_manifest_payload: bytes,
    records: list[dict[str, object]],
) -> dict[str, object]:
    expected_directories = package_directories(records)
    expected_files = [
        ("payload/package-manifest.json", expected_manifest_payload, 0o400),
        *[
            (f"payload/{item.archive_path}", payload, item.mode)
            for item, payload in sorted(source_payloads, key=lambda pair: pair[0].archive_path)
        ],
    ]
    try:
        archive = tarfile.open(fileobj=io.BytesIO(package_payload), mode="r:")
    except (tarfile.TarError, OSError) as exc:
        raise BuildError("qualification package is not a readable tar archive") from exc
    with archive:
        members = archive.getmembers()
        expected_names = expected_directories + [name for name, _payload, _mode in expected_files]
        if [member.name for member in members] != expected_names:
            fail("qualification package member names/order differ")
        if len(expected_names) != len(set(expected_names)):
            fail("internal expected package inventory is not unique")
        for index, directory in enumerate(expected_directories):
            member = members[index]
            if (
                not member.isdir()
                or member.mode != 0o700
                or member.size != 0
                or member.linkname != ""
                or member.pax_headers
            ):
                fail(f"qualification package directory metadata differs: {directory}")
        offset = len(expected_directories)
        for member, (name, expected_payload, expected_mode) in zip(
            members[offset:], expected_files, strict=True
        ):
            if (
                not member.isreg()
                or member.name != name
                or member.mode != expected_mode
                or member.size != len(expected_payload)
                or member.linkname != ""
                or member.pax_headers
            ):
                fail(f"qualification package file metadata differs: {name}")
            stream = archive.extractfile(member)
            if stream is None or stream.read() != expected_payload:
                fail(f"qualification package file payload differs: {name}")
        for member in members:
            if (
                member.uid != 0
                or member.gid != 0
                or member.uname not in ("", None)
                or member.gname not in ("", None)
                or member.mtime != 0
                or member.devmajor != 0
                or member.devminor != 0
            ):
                fail(f"qualification package ownership/time metadata differs: {member.name}")
    manifest = strict_json(expected_manifest_payload, label="package manifest")
    if (
        set(manifest) != {"governance_commit", "members", "schema", "status", "version"}
        or manifest.get("governance_commit") != GOVERNANCE_COMMIT
        or manifest.get("members") != records
        or manifest.get("schema") != PACKAGE_SCHEMA
        or manifest.get("status") != "sealed-offline-package"
        or manifest.get("version") != 1
    ):
        fail("qualification package manifest semantics differ")
    rebuilt = render_package(source_payloads, expected_manifest_payload, records)
    if rebuilt != package_payload:
        fail("qualification package is not byte-identical to deterministic reconstruction")
    return {
        "directories": len(expected_directories),
        "manifest_bytes": len(expected_manifest_payload),
        "manifest_sha256": sha256(expected_manifest_payload),
        "members": len(members),
    }


def build() -> dict[str, object]:
    verify_repository()
    for output in (BUNDLE, PACKAGE):
        if output.exists() or output.is_symlink():
            fail(f"refusing to overwrite output: {output}")
    # Render to stdout first, then claim the preserved path with Python's
    # exclusive-create primitive.  This prevents Git from winning a TOCTOU
    # race by truncating or replacing a path checked above.  Single-threaded
    # packing also makes the exact bundle bytes reproducible.
    rendered_bundle = render_bundle()
    write_new(BUNDLE, rendered_bundle)
    bundle_payload = stable_bytes(BUNDLE, label="sealed governance bundle")
    if bundle_payload != rendered_bundle:
        fail("preserved governance bundle differs from exact stdout render")
    verify_bundle(bundle_payload)

    source_payloads, manifest, records = collect_sources(bundle_payload)
    package_payload = render_package(source_payloads, manifest, records)
    write_new(PACKAGE, package_payload)
    inspection = inspect_package(package_payload, source_payloads, manifest, records)
    os.chmod(BUNDLE, stat.S_IREAD)
    os.chmod(PACKAGE, stat.S_IREAD)
    if render_bundle() != bundle_payload:
        fail("governance bundle is not byte-identical to deterministic regeneration")
    verify_repository()
    return {
        "bundle": {"bytes": len(bundle_payload), "path": str(BUNDLE), "sha256": sha256(bundle_payload)},
        "governance_commit": GOVERNANCE_COMMIT,
        "manifest": {"bytes": len(manifest), "members": len(records), "sha256": sha256(manifest)},
        "package": {"bytes": len(package_payload), "path": str(PACKAGE), "sha256": sha256(package_payload)},
        "package_inspection": inspection,
        "status": "offline-package-created",
    }


def audit() -> dict[str, object]:
    verify_repository()
    package_payload = stable_bytes(PACKAGE, label="sealed qualification package")
    bundle_payload = stable_bytes(BUNDLE, label="sealed governance bundle")
    verify_bundle(bundle_payload)
    if render_bundle() != bundle_payload:
        fail("governance bundle differs from deterministic regeneration")
    source_payloads, manifest, records = collect_sources(bundle_payload)
    inspection = inspect_package(package_payload, source_payloads, manifest, records)
    verify_repository()
    return {
        "bundle": {"bytes": len(bundle_payload), "sha256": sha256(bundle_payload)},
        "governance_commit": GOVERNANCE_COMMIT,
        "package": {"bytes": len(package_payload), "sha256": sha256(package_payload)},
        "package_inspection": inspection,
        "status": "offline-package-audit-passed",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Build", "Audit"), default="Audit")
    args = parser.parse_args()
    result = build() if args.mode == "Build" else audit()
    print(canonical(result).decode("ascii"), end="")


if __name__ == "__main__":
    main()
