"""One-pass, exclusive download of public SDK sources; never imports or runs them."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

COMMIT = "06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1"
REPOSITORY = "https://github.com/Cerebras/sdk-examples"
PREFIX = "benchmarks/spmv-hypersparse/"
SOURCE_FILES = (
    "LICENSE",
    *(PREFIX + name for name in (
        "README.rst", "run.py", "preprocess.py", "memory_usage.py",
        "src/kernel.csl", "src/layout.csl",
        "src/hypersparse_spmv/pe.csl", "src/hypersparse_spmv/layout.csl",
        "src/allreduce2R1E/pe.csl", "src/allreduce2R1E/layout.csl",
    )),
)


def fetch(output: Path) -> dict:
    """Create a fresh directory; a partial failure is retained, never retried."""
    output = Path(output)
    output.mkdir(parents=False, exist_ok=False)
    records = {}
    for name in SOURCE_FILES:
        url = f"https://raw.githubusercontent.com/Cerebras/sdk-examples/{COMMIT}/{name}"
        request = urllib.request.Request(url, headers={"User-Agent": "qeq-sdk-source-audit-v1"})
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status != 200 or response.geturl() != url:
                raise RuntimeError(f"Unexpected source response: {name}")
            data = response.read(2_000_001)
        if not data or len(data) > 2_000_000:
            raise ValueError(f"Invalid source size: {name}")
        data.decode("utf-8")
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as handle:
            handle.write(data)
        records[name] = {
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "git_blob_sha1": hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest(),
            "url": url,
        }
    manifest = {
        "schema": "qeq-sdk-hypersparse-upstream-v1", "repository": REPOSITORY,
        "commit": COMMIT, "upstream_ref": "refs/heads/rel-sdk-2.10.0",
        "ref_type": "branch", "files": records,
        "scope": "public source custody only; no compiler or runtime qualification",
    }
    raw = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    with (output / "SOURCE_MANIFEST.json").open("xb") as handle:
        handle.write(raw)
    return {"manifest_sha256": hashlib.sha256(raw).hexdigest(), "files": len(records),
            "commit": COMMIT}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(fetch(args.output), sort_keys=True))
