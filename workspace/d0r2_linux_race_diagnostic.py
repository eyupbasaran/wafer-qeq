from __future__ import annotations

import importlib.util
import json
import os
import stat
import sys
from pathlib import Path

SOURCE = Path(
    "/home/ubuntu/wafer-qeq-d0r2-source-v1/"
    "tools/exp016_d0r2_sdk_readiness.py"
)
ROOT = Path(
    "/home/ubuntu/wafer-qeq-d0r2-qualification-5c67953-q4/"
    "race-diagnostic-sdk"
)

spec = importlib.util.spec_from_file_location("d0r2_readiness_diagnostic", SOURCE)
assert spec is not None and spec.loader is not None
readiness = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = readiness
spec.loader.exec_module(readiness)

ROOT.mkdir(mode=0o755)
ROOT.chmod(0o755)
payload = ROOT / "payload.bin"
payload.write_bytes(b"x")
payload.chmod(0o644)

real_stat = os.stat
events: list[dict[str, object]] = []
named_stats = 0


def raced_stat(
    path: object,
    *args: object,
    **kwargs: object,
) -> os.stat_result:
    global named_stats
    matched = (
        path == "payload.bin"
        and kwargs.get("dir_fd") is not None
        and kwargs.get("follow_symlinks") is False
    )
    if matched:
        named_stats += 1
        if named_stats == 2:
            payload.chmod(0o600)
            events.append(
                {
                    "event": "chmod-before-stat",
                    "mode_octal": f"{stat.S_IMODE(os.lstat(payload).st_mode):04o}",
                }
            )
    result = real_stat(path, *args, **kwargs)
    if matched:
        events.append(
            {
                "event": "named-stat",
                "index": named_stats,
                "mode_octal": f"{stat.S_IMODE(result.st_mode):04o}",
            }
        )
    return result


readiness.os.stat = raced_stat
try:
    snapshot = readiness._scan_sdk_tree_once(
        ROOT,
        expected_uid=int(os.getuid()),
        _allow_root_sticky_ancestors=True,
    )
finally:
    readiness.os.stat = real_stat

print(
    json.dumps(
        {
            "events": events,
            "named_stats": named_stats,
            "snapshot": snapshot,
        },
        allow_nan=False,
        ensure_ascii=True,
        indent=2,
        sort_keys=True,
    )
)
