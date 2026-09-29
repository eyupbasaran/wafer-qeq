"""Reproducible, non-authorizing checker-TCB inventory for Experiment016.

This module reads Python source only.  It does not import the observation
checker, compiler-fact parser, compiler wrapper, SDK, runtime, or simulator.
The generated record is a development snapshot for review; it is neither a
launch capability nor evidence of external review, freezing, or timestamping.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import stat


MANIFEST_SCHEMA = "waferqeq.experiment016.checker-tcb.v1"
MANIFEST_VERSION = 1
SOURCE_NAMES = (
    "checker_tcb_v1.py",
    "compiler_facts_v2.py",
    "observe_compile_v2.py",
)
DYNAMIC_DEPENDENCIES = {
    "observe_compile_v2.py": ("compiler_facts_v2.py",),
}
INVOCATION_PROFILES = {
    "checker_tcb_generation": {
        "argv_template": [
            "python3",
            "experiments/016_generic_csl_backend/checker_tcb_v1.py",
        ],
        "interpreter_identity_authenticated": False,
        "mode": "direct-file",
        "package_init_executed": False,
        "working_directory": "repository-root",
    },
    "compile_observation": {
        "argv_template": [
            "python3",
            "experiments/016_generic_csl_backend/observe_compile_v2.py",
            "--run-root",
            "<absolute-run-root>",
            "--output",
            "<absolute-output-path>",
        ],
        "interpreter_identity_authenticated": False,
        "mode": "direct-file",
        "package_init_executed": False,
        "working_directory": "repository-root",
    },
}
PROHIBITED_MODULE_ROOTS = (
    "audit_compile",
    "cerebras",
    "cerebras_appliance",
    "compile_development",
    "ftplib",
    "http",
    "paramiko",
    "requests",
    "runtime_production_child",
    "runtime_production_parent",
    "runtime_production_protocol",
    "runtime_untimed",
    "socket",
    "subprocess",
    "urllib",
)


class CheckerTcbError(RuntimeError):
    """The static checker source closure is unsafe or malformed."""


def _canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _stat_is_reparse(info: os.stat_result) -> bool:
    attributes = getattr(info, "st_file_attributes", 0)
    marker = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(attributes & marker)


def _read_stable_source(path: Path, *, root: Path) -> bytes:
    before = path.lstat()
    if (
        stat.S_ISLNK(before.st_mode)
        or _stat_is_reparse(before)
        or not stat.S_ISREG(before.st_mode)
        or int(before.st_nlink) != 1
    ):
        raise CheckerTcbError(f"unsafe checker source: {path.name}")
    resolved = path.resolve(strict=True)
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise CheckerTcbError(
            f"checker source escapes its root: {path.name}"
        ) from error
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    payload = bytearray()
    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode):
            raise CheckerTcbError(f"opened checker source is not regular: {path.name}")
        if (
            int(opened.st_dev),
            int(opened.st_ino),
            int(opened.st_size),
            int(opened.st_nlink),
        ) != (
            int(before.st_dev),
            int(before.st_ino),
            int(before.st_size),
            int(before.st_nlink),
        ):
            raise CheckerTcbError(f"checker source changed before read: {path.name}")
        while len(payload) < int(before.st_size):
            chunk = os.read(
                descriptor,
                min(1 << 20, int(before.st_size) - len(payload)),
            )
            if not chunk:
                raise CheckerTcbError(f"checker source ended early: {path.name}")
            payload.extend(chunk)
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_path = path.lstat()
    identity = (
        int(before.st_dev),
        int(before.st_ino),
        int(before.st_size),
        int(getattr(before, "st_mtime_ns", 0)),
        int(before.st_nlink),
    )
    for observed in (after_open, after_path):
        if (
            int(observed.st_dev),
            int(observed.st_ino),
            int(observed.st_size),
            int(getattr(observed, "st_mtime_ns", 0)),
            int(observed.st_nlink),
        ) != identity:
            raise CheckerTcbError(f"checker source changed while read: {path.name}")
    return bytes(payload)


def _is_docstring_statement(node: ast.stmt) -> bool:
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def _import_names(tree: ast.AST) -> tuple[str, ...]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            prefix = "." * node.level
            if node.module is not None:
                names.add(prefix + node.module)
            else:
                names.update(prefix + alias.name for alias in node.names)
    return tuple(sorted(names))


def _source_metrics(
    payload: bytes,
    *,
    relative_path: str,
) -> tuple[dict[str, object], tuple[str, ...]]:
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise CheckerTcbError(
            f"checker source is not UTF-8: {relative_path}"
        ) from error
    try:
        tree = ast.parse(text, filename=relative_path)
    except SyntaxError as error:
        raise CheckerTcbError(
            f"checker source is not valid Python: {relative_path}"
        ) from error
    statements = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.stmt) and not _is_docstring_statement(node)
    ]
    executable_lines: set[int] = set()
    for node in statements:
        start = getattr(node, "lineno", None)
        end = getattr(node, "end_lineno", start)
        if start is not None and end is not None:
            executable_lines.update(range(start, end + 1))
    metrics: dict[str, object] = {
        "ast_expression_count": sum(
            isinstance(node, ast.expr) for node in ast.walk(tree)
        ),
        "ast_node_count": sum(1 for _ in ast.walk(tree)),
        "ast_statement_count_excluding_docstrings": len(statements),
        "executable_source_line_count": len(executable_lines),
        "path": relative_path,
        "sha256": _sha256(payload),
        "size_bytes": len(payload),
        "source_line_count": len(text.splitlines()),
    }
    return metrics, _import_names(tree)


def _internal_dependencies(
    source_name: str,
    imports: tuple[str, ...],
) -> tuple[str, ...]:
    dependencies = set(DYNAMIC_DEPENDENCIES.get(source_name, ()))
    for name in imports:
        stripped = name.lstrip(".")
        root = stripped.split(".", 1)[0]
        candidate = f"{root}.py"
        if candidate in SOURCE_NAMES:
            dependencies.add(candidate)
    return tuple(sorted(dependencies))


def _prohibited_violations(
    imports_by_file: dict[str, tuple[str, ...]],
) -> tuple[dict[str, str], ...]:
    violations: list[dict[str, str]] = []
    prohibited = set(PROHIBITED_MODULE_ROOTS)
    for source_name, imports in sorted(imports_by_file.items()):
        for imported in imports:
            root = imported.lstrip(".").split(".", 1)[0]
            if root in prohibited:
                violations.append(
                    {
                        "import": imported,
                        "source": source_name,
                    }
                )
    return tuple(violations)


def build_manifest() -> dict[str, object]:
    """Return the deterministic current checker-TCB development snapshot."""

    root = Path(__file__).resolve(strict=True).parent
    source_records: list[dict[str, object]] = []
    imports_by_file: dict[str, tuple[str, ...]] = {}
    for name in SOURCE_NAMES:
        path = root / name
        payload = _read_stable_source(path, root=root)
        record, imports = _source_metrics(payload, relative_path=name)
        source_records.append(record)
        imports_by_file[name] = imports
    violations = _prohibited_violations(imports_by_file)
    if violations:
        raise CheckerTcbError("checker source imports a prohibited dependency")
    core: dict[str, object] = {
        "authority": {
            "execution_eligible": False,
            "simulator_launch_authorized": False,
            "timing_eligible": False,
            "wse_launch_authorized": False,
        },
        "dependency_graph": {
            name: list(_internal_dependencies(name, imports_by_file[name]))
            for name in SOURCE_NAMES
        },
        "imports": {name: list(imports_by_file[name]) for name in SOURCE_NAMES},
        "invocation_profiles": INVOCATION_PROFILES,
        "manifest_schema": MANIFEST_SCHEMA,
        "manifest_version": MANIFEST_VERSION,
        "prohibited_import_ledger": {
            "no_prohibited_imports_observed": True,
            "prohibited_module_roots": list(PROHIBITED_MODULE_ROOTS),
            "violations": [],
        },
        "review_state": {
            "external_reviewed": False,
            "externally_timestamped": False,
            "frozen": False,
            "state": "development-generated-unfrozen",
        },
        "size_definition": {
            "executable_source_line_count": (
                "union of source lines spanned by Python ast.stmt nodes, "
                "excluding string-only docstring statements"
            ),
            "source_bytes": "exact UTF-8 file byte length",
        },
        "source_files": source_records,
        "totals": {
            "ast_node_count": sum(
                int(record["ast_node_count"]) for record in source_records
            ),
            "ast_statement_count_excluding_docstrings": sum(
                int(record["ast_statement_count_excluding_docstrings"])
                for record in source_records
            ),
            "executable_source_line_count": sum(
                int(record["executable_source_line_count"]) for record in source_records
            ),
            "size_bytes": sum(int(record["size_bytes"]) for record in source_records),
            "source_line_count": sum(
                int(record["source_line_count"]) for record in source_records
            ),
        },
    }
    return {
        **core,
        "manifest_sha256": _sha256(_canonical_json_bytes(core)),
    }


def _write_fresh(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        raise CheckerTcbError("TCB output path must be fresh")
    parent = path.parent.resolve(strict=True)
    if not parent.is_dir():
        raise CheckerTcbError("TCB output parent is not a directory")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_BINARY", 0)
    descriptor = os.open(path, flags, 0o600)
    try:
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a deterministic, non-authorizing Experiment016 "
            "checker-TCB development snapshot."
        )
    )
    parser.add_argument("--output", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    payload = _canonical_json_bytes(build_manifest()) + b"\n"
    if arguments.output is None:
        os.write(1, payload)
    else:
        _write_fresh(arguments.output, payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
