from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
PROBE_REPOSITORY_PATH = "tools/exp016_cslc_version_probe_v1"
PROBE_PATH = REPOSITORY_ROOT / PROBE_REPOSITORY_PATH
EXPECTED_PROBE = (
    b"#!/usr/bin/dash\n"
    b"set -eu\n"
    b"\n"
    b'if [ "$#" -ne 1 ] || [ "$1" != "--version" ]; then\n'
    b"    exit 64\n"
    b"fi\n"
    b"\n"
    b"unset CMADDR CS_IP_ADDR\n"
    b"unset APPTAINERENV_CMADDR APPTAINERENV_CS_IP_ADDR\n"
    b"unset SINGULARITYENV_CMADDR SINGULARITYENV_CS_IP_ADDR\n"
    b"\n"
    b"exec /usr/bin/apptainer exec --cleanenv \\\n"
    b"    /home/ubuntu/software/cerebras/sdk/cs_sdk/"
    b"sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif \\\n"
    b"    /cb/toolchains/cslang/rel-sdk-2.10.0/"
    b"202604012315-1813-1394a6ea/bin/cslc-driver \\\n"
    b'    "$@"\n'
)
EXPECTED_SHA256 = "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"


def test_version_probe_exact_bytes_hash_and_shebang() -> None:
    payload = PROBE_PATH.read_bytes()

    assert payload == EXPECTED_PROBE
    assert len(payload) == 456
    assert hashlib.sha256(payload).hexdigest() == EXPECTED_SHA256
    assert payload.splitlines()[0] == b"#!/usr/bin/dash"
    assert b"\r" not in payload


def test_version_probe_is_git_executable() -> None:
    completed = subprocess.run(
        ("git", "ls-files", "-s", "--", PROBE_REPOSITORY_PATH),
        cwd=REPOSITORY_ROOT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        shell=False,
        text=True,
    )

    fields = completed.stdout.strip().split()
    assert fields[0] == "100755"
    assert fields[3] == PROBE_REPOSITORY_PATH
