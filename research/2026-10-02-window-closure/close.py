"""One-shot read-only science-window closure; no solver, VM or publication call."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
REPO = ROOT / "github_publication_20260929_v1/repository"
DEADLINE = dt.datetime(2026, 10, 2, 9, tzinfo=dt.timezone.utc)
EXPECTED_HEAD = "6376eeb9e0891e208cd02cc82eb3ba0b70e6ac91"
FILES = {
    "openmm_review_publication_20261002_v1/openmm-critical-review-packet-v1.zip": "19e114c0be5c7bcfb9854a8e2875d9d4cb58ac75677d1bce9ef7cfc31f1e95de",
    "openmm_preservation_check_20261002_v1/RESULT.json": "b7a8f6edba8883ff25188bf6aea4d74ab99f3288df32f12b04e60078f162ddc2",
    "openmm_review_addendum_publication_20261002_v1/PUBLICATION_RECEIPT.json": "07320350a8d955c2e2c8aa9e23d069e6b7cd5a18051896d7feebba201e8871ae",
    "contract_case_comparison_20261002_v1/EVIDENCE.json": "087690d684afc6ca2d8e218fac08d34fe895ed38fbc2881f27dbb4113ecd3cf7",
    "openmm_review_handoff_20261002_v1/PRO_REVIEW_TR.md": "f1b9b8d6abcbc8d0ff93239f0b2746cf71119a8f9a98a0b751f1749f62f9b781",
    "openmm_manuscript_20261002_v1/manuscript.tex": "d889b6c831efee49bb640128130c7e7a0ca1de8021e7060e6c12f7e8abfdcb71",
}


def now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def main() -> None:
    started = now()
    if started < DEADLINE:
        raise SystemExit("Refusing to certify closure before the authorized deadline")
    output = OUT / "CLOSURE.json"
    if output.exists():
        raise SystemExit("One-shot closure already exists; inspect it instead of retrying")
    start = time.monotonic()
    commands = []
    errors = []

    def command(argv: list[str]) -> str | None:
        if time.monotonic() - start > 90:
            errors.append("90-second closure bound reached")
            return None
        try:
            result = subprocess.run(argv, cwd=REPO, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=20)
            commands.append({"argv": argv, "exit_code": result.returncode,
                             "stdout": result.stdout, "stderr": result.stderr})
            if result.returncode:
                errors.append("Command failed: " + argv[0])
                return None
            return result.stdout.strip()
        except subprocess.TimeoutExpired:
            errors.append("Command exceeded 20-second bound: " + argv[0])
            return None

    hashes = []
    for relative, expected in FILES.items():
        path = ROOT / relative
        actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        hashes.append({"path": relative, "expected_sha256": expected,
                       "actual_sha256": actual, "matched": actual == expected})
        if actual != expected:
            errors.append("Changed or missing critical file: " + relative)
    head = command(["git", "rev-parse", "HEAD"])
    status = command(["git", "status", "--porcelain=v1"])
    refs = command(["git", "ls-remote", "--heads", "origin", "main",
                    "research/openmm-review-handoff-20261002-v1"])
    if head != EXPECTED_HEAD:
        errors.append("Local HEAD differs from the last verified private checkpoint")
    if status not in ("", None):
        errors.append("Repository has pending changes")
    remote_expected = {
        EXPECTED_HEAD + "\trefs/heads/main",
        EXPECTED_HEAD + "\trefs/heads/research/openmm-review-handoff-20261002-v1",
    }
    if refs is None or set(refs.splitlines()) != remote_expected:
        errors.append("Remote heads do not match the expected checkpoint")
    powershell = shutil.which("pwsh") or shutil.which("powershell")
    census_command = (
        "$ErrorActionPreference='Stop'; @(" 
        "Get-CimInstance Win32_Process | Where-Object { "
        "$_.Name -match '^(python|pythonw|pypy|native-readback|lmp|mpiexec|cs_python|cslc|simulator)' "
        f"-and $_.ProcessId -ne {os.getpid()} "
        "} | Select-Object Name,ProcessId,CreationDate) | ConvertTo-Json -Compress"
    )
    census_time = now().isoformat()
    census_raw = command([powershell, "-NoProfile", "-Command", census_command]) if powershell else None
    if census_raw is None:
        processes = None
        errors.append("Process census unavailable")
    else:
        processes = json.loads(census_raw) if census_raw else []
        if isinstance(processes, dict):
            processes = [processes]
        if processes:
            errors.append("Recognized scientific runtime process remains; no termination attempted")
    result = {
        "status": "WINDOW_CLOSED_CHECKS_PASSED" if not errors else "WINDOW_CLOSED_WITH_OPEN_CHECKS",
        "deadline_utc": DEADLINE.isoformat(), "started_utc": started.isoformat(),
        "completed_utc": now().isoformat(), "process_census_utc": census_time,
        "recognized_scientific_processes_excluding_own_observer": processes,
        "process_census_scope": "Point-in-time local name-filtered census, not proof about arbitrary processes or a VM",
        "new_science_launched": 0, "vm_connections": 0, "public_contacts": 0,
        "critical_files": hashes, "local_head": head, "working_tree_status": status,
        "remote_heads": refs, "commands": commands, "errors": errors,
        "full_preservation_check_reference": "openmm_preservation_check_20261002_v1/RESULT.json",
        "independent_reproduction": False, "publication_readiness_established": False,
        "current_outcome": "Concrete defects; strong bug report and plausible short verification case study candidate",
        "no_later_window_inferred": True, "remaining_disk_bytes": shutil.disk_usage(ROOT).free,
        "elapsed_seconds": time.monotonic() - start,
        "receipt_scope": "Closure and critical-file custody only, not a fresh all-file audit or scientific rerun",
    }
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(json.dumps({"status": result["status"], "errors": errors,
                      "completed_utc": result["completed_utc"], "output": str(output)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
