"""Emit an in-memory SDK-derived bounds-fix candidate. Never writes vendor files."""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

STAGE_A = Path(__file__).resolve().parent.parent
LOADER_SHA256 = "054f3c23709ade02c6904dbf5f3f47e3383c3ad05dc01bf4e31186a1d283fe64"
PE_PATH = "benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl"
SOURCE_SHA256 = "f9a78343009e8056303fd05fde65002b7400b69408b17d1959c87fde0d9f7491"

OLD_INIT = "north_train_start_idx = (local_nnz_cols.*)[0] - 1;     // this will be in reverse (decreasing) order"
NEW_INIT = "north_train_start_idx = (local_nnz_cols.*)[0];     // SDK-derived bounds fix: one-past remaining count"
OLD_LOOP = """    // start_idx is initialized to `local_nnz_cols`, and goes in reverse
    while (i >= 0 and (mat_col_idx_buf.*)[i] >= x_low_idx and (mat_col_idx_buf.*)[i] < x_high_idx) : (i -= 1) {
        var local_col_idx = (mat_col_idx_buf.*)[i]; // local col idx"""
NEW_LOOP = """    // SDK-derived bounds fix: i is the remaining one-past count.
    while (i > 0) {
        const next_col_idx = (mat_col_idx_buf.*)[i - 1];
        if (next_col_idx < x_low_idx or next_col_idx >= x_high_idx) {
            break;
        }
        i -= 1;
        var local_col_idx = (mat_col_idx_buf.*)[i]; // local col idx"""


def patch_pe(source: bytes) -> bytes:
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
        raise ValueError("Official PE source pin differs")
    text = source.decode("utf-8")
    for old, new in ((OLD_INIT, NEW_INIT), (OLD_LOOP, NEW_LOOP)):
        if text.count(old) != 1 or new in text:
            raise ValueError("Exact bounds-fix replacement occurrence mismatch")
        text = text.replace(old, new, 1)
    candidate = text.encode("utf-8")
    restored = text.replace(NEW_LOOP, OLD_LOOP, 1).replace(NEW_INIT, OLD_INIT, 1).encode("utf-8")
    if restored != source:
        raise ValueError("Bounds-fix reversal did not reproduce exact official source")
    return candidate


def generate_candidate(vendor_root=None):
    loader_path = STAGE_A / "upstream.py"
    before = loader_path.read_bytes()
    if hashlib.sha256(before).hexdigest() != LOADER_SHA256:
        raise ValueError("Stage-A loader pin differs")
    spec = importlib.util.spec_from_file_location("_qeq_authenticated_upstream_for_bounds", loader_path)
    module = importlib.util.module_from_spec(spec)
    # Execute exactly the already verified local helper bytes, avoiding a reread race.
    exec(compile(before, str(loader_path), "exec"), module.__dict__)
    original = module.authenticate(vendor_root or STAGE_A / "vendor-v1")
    if loader_path.read_bytes() != before:
        raise ValueError("Stage-A loader changed during authentication")
    source = dict(original)
    source[PE_PATH] = patch_pe(original[PE_PATH])
    changed = [path for path in original if source[path] != original[path]]
    if changed != [PE_PATH]:
        raise ValueError("Candidate changed an unexpected source")
    manifest = {
        "schema": "qeq-sdk-derived-bounds-fix-candidate-v1",
        "identity": "SDK-derived one-past-count bounds-fix candidate; not unmodified official SDK",
        "upstream_commit": module.COMMIT,
        "upstream_manifest_sha256": module.MANIFEST_SHA256,
        "changed_files": changed, "replacement_count": 2,
        "source_changes": "Reverse cursor initialization and guarded one-past loop only.",
        "compiler_executed": False, "device_executed": False,
        "files": {path: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                          "upstream_sha256": hashlib.sha256(original[path]).hexdigest(),
                          "modified": data != original[path]}
                  for path, data in sorted(source.items())},
    }
    return {"sources": source, "manifest": manifest}
