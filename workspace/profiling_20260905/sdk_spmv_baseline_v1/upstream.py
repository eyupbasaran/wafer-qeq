"""Authenticate public source bytes, then load six named host-only functions.

No import or execution of run.py's module-level SDK, file, compiler or driver code.
The source manifest itself is pinned here independently of its per-file entries.
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
from pathlib import Path
import numpy as np

COMMIT = "06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1"
MANIFEST_SHA256 = "e52dd46cb606a59d471d23666c385f5125ad37cb47b8f63985ceef8c8d7dd8a3"
PREFIX = "benchmarks/spmv-hypersparse/"
SOURCE_FILES = (
    "LICENSE", *(PREFIX + name for name in (
        "README.rst", "run.py", "preprocess.py", "memory_usage.py",
        "src/kernel.csl", "src/layout.csl", "src/hypersparse_spmv/pe.csl",
        "src/hypersparse_spmv/layout.csl", "src/allreduce2R1E/pe.csl",
        "src/allreduce2R1E/layout.csl",
    )),
)
FUNCTIONS = {
    "preprocess.py": ("preprocess",),
    "memory_usage.py": ("memory_per_pe",),
    "run.py": ("dist_x_to_hwl", "unpad_3d_to_1d", "hwl_to_oned_colmajor",
               "oned_to_hwl_colmajor"),
}


def authenticate(root_path: str | Path) -> dict[str, bytes]:
    root = Path(root_path)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Upstream root must be an ordinary directory")
    manifest_path = root / "SOURCE_MANIFEST.json"
    if manifest_path.is_symlink():
        raise ValueError("Symlink manifest rejected")
    raw = manifest_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError("Upstream manifest digest mismatch")
    manifest = json.loads(raw)
    if (manifest["schema"] != "qeq-sdk-hypersparse-upstream-v1"
            or manifest["commit"] != COMMIT
            or manifest["upstream_ref"] != "refs/heads/rel-sdk-2.10.0"
            or set(manifest["files"]) != set(SOURCE_FILES)):
        raise ValueError("Upstream manifest identity mismatch")
    observed = set()
    for item in root.rglob("*"):
        if item.is_symlink():
            raise ValueError("Symlink in upstream tree rejected")
        if item.is_file():
            observed.add(item.relative_to(root).as_posix())
    if observed != set(SOURCE_FILES) | {"SOURCE_MANIFEST.json"}:
        raise ValueError("Upstream inventory mismatch")
    result = {}
    for name in SOURCE_FILES:
        data = (root / name).read_bytes()
        record = manifest["files"][name]
        if len(data) != record["bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
            raise ValueError(f"Upstream source digest mismatch: {name}")
        expected_url = f"https://raw.githubusercontent.com/Cerebras/sdk-examples/{COMMIT}/{name}"
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if record["url"] != expected_url or record["git_blob_sha1"] != blob:
            raise ValueError(f"Upstream source provenance mismatch: {name}")
        result[name] = data
    return result


def load_upstream(root_path: str | Path) -> dict:
    """Return five numerical/layout callables plus memory_per_pe."""
    sources = authenticate(root_path)
    loaded = {}
    for filename, names in FUNCTIONS.items():
        path = PREFIX + filename
        tree = ast.parse(sources[path].decode("utf-8"), filename=path)
        definitions = [node for node in tree.body
                       if isinstance(node, ast.FunctionDef) and node.name in names]
        if sorted(node.name for node in definitions) != sorted(names):
            raise ValueError(f"Named function inventory mismatch: {filename}")
        if any(node.decorator_list for node in definitions):
            raise ValueError("Decorated upstream helpers rejected")
        subset = ast.Module(body=definitions, type_ignores=[])
        namespace = {"np": np, "math": math}
        exec(compile(subset, path, "exec"), namespace)
        loaded.update((name, namespace[name]) for name in names)
    return loaded
