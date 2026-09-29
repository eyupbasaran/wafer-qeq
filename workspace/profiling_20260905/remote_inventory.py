"""Read-only inventory for the newly authorized profiling VM."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess


def run(args):
    p = subprocess.run(args, capture_output=True, text=True, timeout=20)
    return {"exit_code": p.returncode, "stdout": p.stdout.strip(), "stderr": p.stderr.strip()}


home = Path.home()
roots = []
for parent in (home, home / "software", home / "software/cerebras", home / "software/cerebras/sdk/cs_sdk", Path("/opt")):
    if parent.is_dir():
        roots.append({"path": str(parent), "entries": sorted(p.name for p in parent.iterdir())[:100]})
processes = run(["ps", "-eo", "pid,comm,args"])
processes["stdout"] = "\n".join(line for line in processes["stdout"].splitlines() if any(s in line.lower() for s in ("cslc", "cs_python", "simfab", "simulator", "apptainer", "singularity")) and "sshd:" not in line)
print(json.dumps({
    "schema": "qeq-profiling-vm-inventory-v1",
    "identity": {"uid": os.getuid(), "user": os.environ.get("USER"), "home": str(home), "hostname": platform.node(), "platform": platform.platform()},
    "tools": {name: shutil.which(name) for name in ("python3", "cs_python", "cslc", "apptainer", "singularity", "git", "tar")},
    "python": run(["python3", "--version"]),
    "disk": run(["df", "-h", str(home)]),
    "memory": run(["free", "-h"]),
    "directories": roots,
    "relevant_processes": processes,
}, indent=2))
