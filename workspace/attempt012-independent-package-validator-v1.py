#!/usr/bin/env python3
"""Read-only independent checks for the G14 Attempt012 qualifier/package.

This validator deliberately does not import or execute the package builder.  It
checks the qualifier bytes (preferably the bytes read directly from the final
tar), executes the declaration prefix under the frozen env-i Bash contract,
performs a generated-script-specific top-level forward-reference scan, and
round-trips a canonical GNU tar entirely in memory.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tarfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Iterable


EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()
FUNCTION_START_RE = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*\(\)[ \t]*\{[ \t]*(?:#.*)?$"
)
ASSIGNMENT_RE = re.compile(
    r"(?:^|[ \t])([A-Za-z_][A-Za-z0-9_]*)(?:\[[^]\n]*\])?\+?=(?!=)"
)
FOR_RE = re.compile(r"^[ \t]*for[ \t]+([A-Za-z_][A-Za-z0-9_]*)[ \t]+in(?:[ \t]|$)")
READ_RE = re.compile(
    r"(?:^|[;|&][ \t]*|[ \t])read(?:[ \t]+-[A-Za-z]+)*[ \t]+([A-Za-z_][A-Za-z0-9_]*)"
)
MAPFILE_RE = re.compile(
    r"(?:^|[;|&][ \t]*|[ \t])(?:mapfile|readarray)(?:[ \t]+-[A-Za-z]+)*[ \t]+([A-Za-z_][A-Za-z0-9_]*)"
)
PRINTF_V_RE = re.compile(r"(?:^|[;|&][ \t]*|[ \t])printf[ \t]+-v[ \t]+([A-Za-z_][A-Za-z0-9_]*)")
HEREDOC_RE = re.compile(
    r"<<(?P<strip>-)?[ \t]*(?:'(?P<single>[A-Za-z_][A-Za-z0-9_]*)'|\"(?P<double>[A-Za-z_][A-Za-z0-9_]*)\"|\\?(?P<bare>[A-Za-z_][A-Za-z0-9_]*))"
)

# These exist under the exact env-i invocation or are special Bash parameters.
INITIAL_NAMES = {
    "HOME",
    "USER",
    "LOGNAME",
    "PATH",
    "IFS",
    "BASH",
    "BASHOPTS",
    "BASHPID",
    "BASH_ALIASES",
    "BASH_ARGC",
    "BASH_ARGV",
    "BASH_CMDS",
    "BASH_LINENO",
    "BASH_SOURCE",
    "BASH_SUBSHELL",
    "BASH_VERSINFO",
    "BASH_VERSION",
    "COMP_WORDBREAKS",
    "DIRSTACK",
    "EPOCHREALTIME",
    "EPOCHSECONDS",
    "EUID",
    "FUNCNAME",
    "GROUPS",
    "HISTCMD",
    "HOSTNAME",
    "HOSTTYPE",
    "LINENO",
    "MACHTYPE",
    "OLDPWD",
    "OPTARG",
    "OPTIND",
    "OSTYPE",
    "PIPESTATUS",
    "PPID",
    "PWD",
    "RANDOM",
    "SECONDS",
    "SHELLOPTS",
    "SHLVL",
    "UID",
    "_",
}


class AuditFailure(RuntimeError):
    pass


@dataclass(frozen=True)
class Reference:
    name: str
    line: int
    expression: str
    guarded: bool


@dataclass(frozen=True)
class ForwardReference:
    name: str
    reference_line: int
    definition_line: int
    expression: str


@dataclass(frozen=True)
class CommandResult:
    argv: tuple[str, ...]
    returncode: int
    stdout: bytes
    stderr: bytes


@dataclass(frozen=True)
class MemberIdentity:
    name: str
    size: int
    sha256: str
    mode: int
    uid: int
    gid: int
    mtime: int
    offset: int
    offset_data: int


def fail(message: str) -> None:
    raise AuditFailure(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def read_stable_regular_file(path: Path) -> tuple[bytes, os.stat_result]:
    try:
        before = path.lstat()
        payload = path.read_bytes()
        after = path.lstat()
    except OSError as exc:
        fail(f"could not read {path}: {exc}")
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        fail(f"not a regular non-symlink file: {path}")
    before_identity = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    )
    after_identity = (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_nlink,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
    )
    if before_identity != after_identity or len(payload) != before.st_size:
        fail(f"file changed while read: {path}")
    return payload, before


def locate_git_program(name: str, explicit: str | None) -> str:
    if explicit:
        candidate = Path(explicit)
        if candidate.is_file():
            return str(candidate)
        fail(f"explicit Git program does not exist: {candidate}")
    roots = (
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git",
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Git",
    )
    relatives = {
        "bash": (Path("bin/bash.exe"), Path("usr/bin/bash.exe")),
        "env": (Path("usr/bin/env.exe"),),
    }
    for root in roots:
        for relative in relatives[name]:
            candidate = root / relative
            if candidate.is_file():
                return str(candidate)
    fail(f"could not locate Git for Windows {name}.exe")


def env_i_bash(
    payload: bytes,
    *,
    syntax_only: bool,
    env_program: str,
) -> CommandResult:
    argv = [
        env_program,
        "-i",
        "HOME=/home/ubuntu",
        "USER=ubuntu",
        "LOGNAME=ubuntu",
        "PATH=/usr/bin:/bin",
        "/usr/bin/bash",
        "--noprofile",
        "--norc",
    ]
    if syntax_only:
        argv.append("-n")
    argv.extend(
        [
            "-s",
            "--",
            "/tmp/attempt012-independent-dummy-builder",
            "0" * 64,
            "1",
        ]
    )
    try:
        completed = subprocess.run(
            argv,
            input=payload,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        fail(f"env-i Bash invocation failed: {exc}")
    return CommandResult(
        tuple(argv), completed.returncode, completed.stdout, completed.stderr
    )


def declaration_prefix(payload: bytes) -> tuple[bytes, int]:
    marker = b"sha256_file() {"
    positions = []
    cursor = 0
    while True:
        position = payload.find(marker, cursor)
        if position < 0:
            break
        if position == 0 or payload[position - 1 : position] in (b"\n", b"\r"):
            positions.append(position)
        cursor = position + 1
    if len(positions) != 1:
        fail(f"expected exactly one line-leading sha256_file() marker, found {len(positions)}")
    position = positions[0]
    if position and payload[position - 1 : position] != b"\n":
        fail("qualifier is not LF-normalized immediately before sha256_file()")
    prefix = payload[:position]
    line = payload[:position].count(b"\n") + 1
    return prefix, line


def heredoc_token(line: str) -> tuple[str, bool] | None:
    match = HEREDOC_RE.search(line)
    if not match:
        return None
    delimiter = match.group("single") or match.group("double") or match.group("bare")
    return delimiter, bool(match.group("strip"))


def top_level_mask(lines: list[str]) -> list[bool]:
    result = [True] * len(lines)
    function_depth = 0
    heredoc: tuple[str, bool] | None = None
    top_heredoc: tuple[str, bool] | None = None
    for index, line in enumerate(lines):
        logical = line.rstrip("\r\n")
        if function_depth:
            result[index] = False
            if heredoc is not None:
                delimiter, strip_tabs = heredoc
                compared = logical.lstrip("\t") if strip_tabs else logical
                if compared == delimiter:
                    heredoc = None
                continue
            heredoc = heredoc_token(logical)
            if heredoc is not None:
                continue
            stripped = logical.strip()
            if stripped == "{" or stripped.endswith("; {"):
                function_depth += 1
            if stripped.startswith("}") and (
                len(stripped) == 1 or stripped[1] in " \t|;&<>"
            ):
                function_depth -= 1
            continue
        if top_heredoc is not None:
            result[index] = False
            delimiter, strip_tabs = top_heredoc
            compared = logical.lstrip("\t") if strip_tabs else logical
            if compared == delimiter:
                top_heredoc = None
            continue
        if FUNCTION_START_RE.fullmatch(logical):
            result[index] = False
            function_depth = 1
            continue
        top_heredoc = heredoc_token(logical)
    if function_depth:
        fail("unterminated shell function while constructing top-level mask")
    if top_heredoc is not None:
        fail("unterminated top-level here-document")
    return result


def mask_quoted_text(line: str) -> str:
    """Preserve shell operators/names but blank quote contents and comments."""
    out = list(line)
    state = "plain"
    index = 0
    while index < len(line):
        char = line[index]
        if state == "single":
            if char == "'":
                state = "plain"
            else:
                out[index] = " "
            index += 1
            continue
        if state == "double":
            # Assignment discovery does not need contents of double quotes.
            if char == "\\" and index + 1 < len(line):
                out[index] = out[index + 1] = " "
                index += 2
                continue
            if char == '"':
                state = "plain"
            else:
                out[index] = " "
            index += 1
            continue
        if char == "#" and (index == 0 or line[index - 1].isspace()):
            for rest in range(index, len(out)):
                out[rest] = " "
            break
        if char == "\\" and index + 1 < len(line):
            out[index] = out[index + 1] = " "
            index += 2
            continue
        if char == "'":
            state = "single"
        elif char == '"':
            state = "double"
        index += 1
    return "".join(out)


def find_definitions(line: str) -> set[str]:
    masked = mask_quoted_text(line)
    names = {match.group(1) for match in ASSIGNMENT_RE.finditer(masked)}
    for pattern in (FOR_RE, READ_RE, MAPFILE_RE, PRINTF_V_RE):
        names.update(match.group(1) for match in pattern.finditer(masked))
    return names


def parameter_name_and_guard(expression: str) -> tuple[str | None, bool]:
    body = expression[2:-1]
    if not body:
        return None, False
    if body.startswith("#"):
        body = body[1:]
    if body.startswith("!"):
        body = body[1:]
    match = re.match(r"([A-Za-z_][A-Za-z0-9_]*)", body)
    if not match:
        return None, False
    name = match.group(1)
    rest = body[match.end() :]
    guarded = bool(re.match(r"(?::?[-+=?])", rest))
    return name, guarded


def find_references(line: str, line_number: int) -> list[Reference]:
    references: list[Reference] = []
    index = 0
    state = "plain"
    while index < len(line):
        char = line[index]
        if state == "single":
            if char == "'":
                state = "plain"
            index += 1
            continue
        if char == "\\":
            index += 2
            continue
        if state == "plain" and char == "#" and (
            index == 0 or line[index - 1].isspace()
        ):
            break
        if char == "'" and state == "plain":
            state = "single"
            index += 1
            continue
        if char == '"':
            state = "plain" if state == "double" else "double"
            index += 1
            continue
        if char != "$":
            index += 1
            continue
        if index + 1 >= len(line):
            index += 1
            continue
        next_char = line[index + 1]
        if next_char == "'":
            # ANSI-C quoted string; parameter expansion is disabled inside it.
            state = "single"
            index += 2
            continue
        if next_char == "{" :
            end = line.find("}", index + 2)
            if end < 0:
                index += 2
                continue
            expression = line[index : end + 1]
            name, guarded = parameter_name_and_guard(expression)
            if name:
                references.append(Reference(name, line_number, expression, guarded))
            index = end + 1
            continue
        if next_char == "(" and index + 2 < len(line) and line[index + 2] == "(":
            end = line.find("))", index + 3)
            if end < 0:
                index += 3
                continue
            arithmetic = line[index + 3 : end]
            for name in re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", arithmetic):
                references.append(
                    Reference(name, line_number, f"$(({arithmetic}))", False)
                )
            index = end + 2
            continue
        if next_char.isalpha() or next_char == "_":
            match = re.match(r"[A-Za-z_][A-Za-z0-9_]*", line[index + 1 :])
            assert match is not None
            name = match.group(0)
            references.append(Reference(name, line_number, "$" + name, False))
            index += 1 + len(name)
            continue
        # Positional and special parameters are intentionally ignored.
        index += 2
    return references


def static_top_level_scan(payload: bytes) -> tuple[list[ForwardReference], dict[str, list[int]], int, int]:
    try:
        text = payload.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        fail(f"qualifier is not strict UTF-8: {exc}")
    if "\r" in text:
        fail("qualifier contains CR bytes; expected LF-only shell")
    lines = text.splitlines(keepends=True)
    top_level = top_level_mask(lines)
    definitions: dict[str, list[int]] = {}
    all_references: list[Reference] = []
    for line_number, (line, is_top_level) in enumerate(zip(lines, top_level), start=1):
        if not is_top_level:
            continue
        for name in find_definitions(line):
            definitions.setdefault(name, []).append(line_number)
        all_references.extend(find_references(line, line_number))

    available = set(INITIAL_NAMES)
    forward: list[ForwardReference] = []
    seen_forward: set[tuple[str, int, int]] = set()
    for line_number, (line, is_top_level) in enumerate(zip(lines, top_level), start=1):
        if not is_top_level:
            continue
        for reference in find_references(line, line_number):
            if reference.guarded or reference.name in available:
                continue
            later = next(
                (
                    definition_line
                    for definition_line in definitions.get(reference.name, [])
                    if definition_line > line_number
                ),
                None,
            )
            if later is not None:
                key = (reference.name, line_number, later)
                if key not in seen_forward:
                    forward.append(
                        ForwardReference(
                            reference.name,
                            line_number,
                            later,
                            reference.expression,
                        )
                    )
                    seen_forward.add(key)
        available.update(find_definitions(line))
    return forward, definitions, sum(top_level), len(all_references)


def canonical_gnu_tar(members: Iterable[tuple[tarfile.TarInfo, bytes]]) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:", format=tarfile.GNU_FORMAT) as archive:
        for observed, payload in members:
            header = tarfile.TarInfo(observed.name)
            header.size = len(payload)
            header.mode = 0o400
            header.uid = 0
            header.gid = 0
            header.uname = ""
            header.gname = ""
            header.mtime = 0
            header.type = tarfile.REGTYPE
            archive.addfile(header, io.BytesIO(payload))
    return output.getvalue()


def parse_expected_member(value: str) -> tuple[str, int, str]:
    try:
        name, size_text, digest = value.rsplit(":", 2)
        size = int(size_text, 10)
    except (ValueError, TypeError):
        raise argparse.ArgumentTypeError("expected NAME:BYTES:SHA256")
    if not name or size < 0 or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise argparse.ArgumentTypeError("expected NAME:BYTES:SHA256")
    return name, size, digest


def read_manifest(path: Path) -> list[tuple[str, int, str]]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        fail(f"could not read expected manifest {path}: {exc}")
    rows = raw.get("members") if isinstance(raw, dict) else raw
    if not isinstance(rows, list):
        fail("expected manifest must be an array or an object with a members array")
    result = []
    for row in rows:
        if not isinstance(row, dict):
            fail("expected manifest member is not an object")
        name, size, digest = row.get("name"), row.get("size"), row.get("sha256")
        if (
            not isinstance(name, str)
            or not isinstance(size, int)
            or size < 0
            or not isinstance(digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", digest) is None
        ):
            fail("expected manifest member identity is malformed")
        result.append((name, size, digest))
    return result


def audit_tar(
    payload: bytes,
    *,
    expected_bytes: int | None,
    expected_sha256: str | None,
    expected_count: int | None,
    expected_members: list[tuple[str, int, str]],
) -> tuple[list[MemberIdentity], dict[str, bytes]]:
    if expected_bytes is not None and len(payload) != expected_bytes:
        fail(f"tar byte count differs: expected {expected_bytes}, observed {len(payload)}")
    digest = sha256(payload)
    if expected_sha256 is not None and digest != expected_sha256:
        fail(f"tar SHA-256 differs: expected {expected_sha256}, observed {digest}")
    try:
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r:") as archive:
            observed = archive.getmembers()
            identities: list[MemberIdentity] = []
            member_payloads: dict[str, bytes] = {}
            canonical_inputs: list[tuple[tarfile.TarInfo, bytes]] = []
            for header in observed:
                name = header.name
                try:
                    encoded = name.encode("ascii", errors="strict")
                except UnicodeEncodeError:
                    fail(f"non-ASCII tar member name: {name!r}")
                pure = PurePosixPath(name)
                if (
                    not encoded
                    or len(encoded) > 255
                    or pure.is_absolute()
                    or pure.name != name
                    or ".." in pure.parts
                ):
                    fail(f"tar member is not a safe flat 1..255-byte name: {name!r}")
                if name in member_payloads:
                    fail(f"duplicate tar member: {name}")
                if (
                    not header.isreg()
                    or header.type != tarfile.REGTYPE
                    or header.mode != 0o400
                    or header.uid != 0
                    or header.gid != 0
                    or header.uname != ""
                    or header.gname != ""
                    or header.mtime != 0
                    or header.pax_headers
                    or header.linkname
                ):
                    fail(f"non-canonical tar metadata: {name}")
                extracted = archive.extractfile(header)
                if extracted is None:
                    fail(f"could not read tar member: {name}")
                body = extracted.read()
                if len(body) != header.size:
                    fail(f"tar member byte count differs from header: {name}")
                member_payloads[name] = body
                canonical_inputs.append((header, body))
                identities.append(
                    MemberIdentity(
                        name,
                        len(body),
                        sha256(body),
                        header.mode,
                        header.uid,
                        header.gid,
                        int(header.mtime),
                        header.offset,
                        header.offset_data,
                    )
                )
    except (OSError, tarfile.TarError) as exc:
        fail(f"could not parse GNU tar: {exc}")
    if expected_count is not None and len(identities) != expected_count:
        fail(
            f"logical tar member count differs: expected {expected_count}, observed {len(identities)}"
        )
    canonical = canonical_gnu_tar(canonical_inputs)
    if canonical != payload:
        mismatch = next(
            (index for index, pair in enumerate(zip(canonical, payload)) if pair[0] != pair[1]),
            min(len(canonical), len(payload)),
        )
        fail(
            "tar is not an exact canonical GNU re-render: "
            f"canonical_bytes={len(canonical)} observed_bytes={len(payload)} first_difference={mismatch}"
        )
    if expected_members:
        actual = [(item.name, item.size, item.sha256) for item in identities]
        if actual != expected_members:
            fail("ordered tar member identity manifest differs")
    return identities, member_payloads


def result_record(command: CommandResult) -> dict[str, object]:
    return {
        "argv": list(command.argv),
        "exit": command.returncode,
        "stdout_bytes": len(command.stdout),
        "stdout_sha256": sha256(command.stdout),
        "stderr_bytes": len(command.stderr),
        "stderr_sha256": sha256(command.stderr),
        "stderr_utf8": command.stderr.decode("utf-8", errors="replace"),
    }


def mutated_forward_read(payload: bytes) -> bytes:
    lines = payload.splitlines(keepends=True)
    declaration_indices = [
        index
        for index, line in enumerate(lines)
        if re.match(rb"^readonly[ \t]+Q4_REL=", line)
    ]
    if len(declaration_indices) != 1:
        fail(
            "mutation self-test requires exactly one line-leading readonly Q4_REL assignment"
        )
    declaration_index = declaration_indices[0]
    reference_indices = [
        index
        for index, line in enumerate(lines)
        if index != declaration_index and b"${Q4_REL}" in line
    ]
    if not reference_indices:
        fail("mutation self-test found no strict ${Q4_REL} consumer")
    consumer_index = reference_indices[0]
    if declaration_index >= consumer_index:
        fail("mutation self-test requires the valid declaration to precede its first consumer")
    declaration = lines.pop(declaration_index)
    consumer_index -= 1
    lines.insert(consumer_index + 1, declaration)
    return b"".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--qualifier", type=Path, required=True)
    parser.add_argument("--tar", type=Path)
    parser.add_argument("--tar-qualifier-name")
    parser.add_argument("--expected-tar-bytes", type=int)
    parser.add_argument("--expected-tar-sha256")
    parser.add_argument("--expected-member-count", type=int)
    parser.add_argument(
        "--expected-member", action="append", default=[], type=parse_expected_member
    )
    parser.add_argument("--expected-manifest", type=Path)
    parser.add_argument("--expect-broken-variable")
    parser.add_argument("--mutation-self-test", action="store_true")
    parser.add_argument("--git-bash")
    parser.add_argument("--git-env")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    # Locate both executables up front, even though env.exe performs the actual
    # exact invocation; this prevents accidental use of WSL/System32 bash.
    git_bash = locate_git_program("bash", args.git_bash)
    git_env = locate_git_program("env", args.git_env)
    qualifier_file_payload, qualifier_meta = read_stable_regular_file(args.qualifier)
    qualifier_payload = qualifier_file_payload
    identities: list[MemberIdentity] = []
    tar_record: dict[str, object] | None = None
    expected_members = list(args.expected_member)
    if args.expected_manifest:
        if expected_members:
            fail("use either --expected-member or --expected-manifest, not both")
        expected_members = read_manifest(args.expected_manifest)
    if args.expected_tar_sha256 and re.fullmatch(
        r"[0-9a-f]{64}", args.expected_tar_sha256
    ) is None:
        fail("--expected-tar-sha256 must be 64 lowercase hexadecimal characters")
    if args.tar:
        tar_payload, tar_meta = read_stable_regular_file(args.tar)
        identities, member_payloads = audit_tar(
            tar_payload,
            expected_bytes=args.expected_tar_bytes,
            expected_sha256=args.expected_tar_sha256,
            expected_count=args.expected_member_count,
            expected_members=expected_members,
        )
        member_name = args.tar_qualifier_name or args.qualifier.name
        if member_name not in member_payloads:
            fail(f"qualifier member missing from tar: {member_name}")
        if member_payloads[member_name] != qualifier_file_payload:
            fail("tar qualifier bytes differ from the independently named qualifier file")
        qualifier_payload = member_payloads[member_name]
        tar_record = {
            "path": str(args.tar.resolve()),
            "bytes": len(tar_payload),
            "sha256": sha256(tar_payload),
            "nlink": tar_meta.st_nlink,
            "canonical_gnu_rerender_equal": True,
            "members": [item.__dict__ for item in identities],
        }

    if not qualifier_payload.startswith(b"#!/bin/bash\n"):
        fail("qualifier does not begin with the exact #!/bin/bash LF shebang")
    prefix, marker_line = declaration_prefix(qualifier_payload)
    syntax = env_i_bash(
        qualifier_payload, syntax_only=True, env_program=git_env
    )
    if syntax.returncode != 0 or syntax.stdout or syntax.stderr:
        fail(
            "env-i bash -n did not pass silently: "
            + json.dumps(result_record(syntax), sort_keys=True)
        )
    forward, definitions, top_level_lines, reference_count = static_top_level_scan(
        qualifier_payload
    )
    prefix_run = env_i_bash(prefix, syntax_only=False, env_program=git_env)

    if args.expect_broken_variable:
        variable = args.expect_broken_variable
        expected_error = re.compile(
            rb"^/usr/bin/bash: line [0-9]+: "
            + re.escape(variable.encode("ascii"))
            + rb": unbound variable\n$"
        )
        if (
            prefix_run.returncode == 0
            or prefix_run.stdout
            or expected_error.fullmatch(prefix_run.stderr) is None
        ):
            fail(
                f"known-broken {variable} prefix did not fail in the exact expected way: "
                + json.dumps(result_record(prefix_run), sort_keys=True)
            )
        if not any(item.name == variable for item in forward):
            fail(f"static scanner did not detect known forward read of {variable}")
        status = "EXPECTED_KNOWN_FAILURE_DETECTED"
    else:
        if prefix_run.returncode != 0 or prefix_run.stdout or prefix_run.stderr:
            fail(
                "declaration-prefix execution did not pass silently: "
                + json.dumps(result_record(prefix_run), sort_keys=True)
            )
        if forward:
            fail(
                "top-level forward references detected: "
                + json.dumps([item.__dict__ for item in forward], sort_keys=True)
            )
        status = "PASS"

    mutation_record: dict[str, object] | None = None
    if args.mutation_self_test:
        mutated = mutated_forward_read(qualifier_payload)
        mutated_forward, _, _, _ = static_top_level_scan(mutated)
        mutated_prefix, _ = declaration_prefix(mutated)
        mutated_run = env_i_bash(mutated_prefix, syntax_only=False, env_program=git_env)
        if not any(item.name == "Q4_REL" for item in mutated_forward):
            fail("mutation self-test static scan accepted a moved-late Q4_REL declaration")
        if (
            mutated_run.returncode == 0
            or mutated_run.stdout
            or b"Q4_REL: unbound variable" not in mutated_run.stderr
        ):
            fail("mutation self-test env-i prefix accepted a moved-late Q4_REL declaration")
        mutation_record = {
            "status": "REJECTED_AS_REQUIRED",
            "forward": [item.__dict__ for item in mutated_forward],
            "prefix": result_record(mutated_run),
        }

    output = {
        "status": status,
        "validator": str(Path(__file__).resolve()),
        "validator_sha256": sha256(Path(__file__).read_bytes()),
        "git_bash": git_bash,
        "git_env": git_env,
        "qualifier": {
            "path": str(args.qualifier.resolve()),
            "bytes": len(qualifier_file_payload),
            "sha256": sha256(qualifier_file_payload),
            "nlink": qualifier_meta.st_nlink,
            "validated_payload_source": "tar-member" if args.tar else "file",
            "declaration_prefix_bytes": len(prefix),
            "sha256_file_marker_line": marker_line,
        },
        "bash_n": result_record(syntax),
        "prefix": result_record(prefix_run),
        "static": {
            "top_level_lines": top_level_lines,
            "named_references": reference_count,
            "defined_names": len(definitions),
            "forward": [item.__dict__ for item in forward],
        },
        "tar": tar_record,
        "mutation": mutation_record,
    }
    print(json.dumps(output, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AuditFailure as exc:
        print(f"ATTEMPT012_INDEPENDENT_AUDIT_ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
