#!/usr/bin/env python3
"""Independently verify an Experiment016 G1-L host receipt.

This verifier intentionally does not import the G1-L collector or
``experiments.016_generic_csl_backend.g1l_contract``.  Security-relevant
identities are duplicated here so that a common implementation error cannot
make an unqualified SDK/runtime installation advance to D0.

A well-formed retained failure is verified as non-advancing.  Only a complete
``qualified-candidate`` receipt returns an advancing result.
"""

from __future__ import annotations

import argparse
import base64
import binascii
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import subprocess
import sys
from typing import Final


RECEIPT_SCHEMA: Final = "waferqeq.experiment016.g1l-qualification-receipt.v1"
RECEIPT_VERSION: Final = 1
RESULT_SCHEMA: Final = "waferqeq.experiment016.g1l-independent-receipt-verification.v1"
QUALIFICATION_CLASS: Final = "same-host-sdk-runtime-qualification"
PASS_STATUS: Final = "qualified-candidate"
FAIL_STATUS: Final = "qualification-failed"
NEXT_GATE: Final = "D0 nonpromotable compiler observation"

G0_PARENT_COMMIT: Final = "a29d94637e2e4cab3c217ad6f28db26f588dde14"
G0_PARENT_TAG: Final = "private-g0-source-v2"
PARENT_G1_SOURCE_COMMIT: Final = "75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33"
PARENT_G1_SOURCE_TAG: Final = "private-g1-exp016-source-v3"
PARENT_G1_SOURCE_TAG_OBJECT: Final = "7fa1b0842d6886ada38cbb14c09da9c647e70dff"
EXPECTED_SOURCE_TAG: Final = "private-g1-exp016-source-v4"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
SOURCE_GATE_CONTRACT_REPOSITORY_PATH: Final = (
    "provenance/g1/exp016-g1-linux-source-gate-v6.json"
)
SOURCE_MANIFEST_REPOSITORY_PATH: Final = (
    "provenance/g1/exp016-g1-source-manifest-v4.jsonl"
)
FROZEN_CONTRACT_REPOSITORY_PATH: Final = (
    "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"
)

EXPECTED_OS_ID: Final = "ubuntu"
EXPECTED_OS_VERSION_ID: Final = "24.04"
EXPECTED_OS_RELEASE_SHA256: Final = (
    "01af466feb100306498c86aa6bad1815e33036019aa34d4362c20f374ea5c829"
)
EXPECTED_ARCHITECTURE: Final = "x86_64"
EXPECTED_HOST_PYTHON: Final = "CPython 3.12.3"
EXPECTED_IN_SIF_PYTHON_STDOUT: Final = b"CPython 3.11.8\n"

SDK_DIRECTORY: Final = "/home/ubuntu/software/cerebras/sdk/cs_sdk"
SDK_SIF_NAME: Final = "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
SDK_SIF_PATH: Final = f"{SDK_DIRECTORY}/{SDK_SIF_NAME}"
SDK_SIF_SIZE_BYTES: Final = 3_456_897_024
SDK_SIF_SHA256: Final = (
    "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
)
CSLC_PATH: Final = f"{SDK_DIRECTORY}/cslc"
CSLC_SIZE_BYTES: Final = 413
CSLC_SHA256: Final = "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
CS_PYTHON_PATH: Final = f"{SDK_DIRECTORY}/cs_python"
CS_PYTHON_SIZE_BYTES: Final = 881
CS_PYTHON_SHA256: Final = (
    "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
)
SDK_DEBUG_SHELL_PATH: Final = f"{SDK_DIRECTORY}/sdk_debug_shell"
SDK_DEBUG_SHELL_SIZE_BYTES: Final = 2_054
SDK_DEBUG_SHELL_SHA256: Final = (
    "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
)

VERSION_PROBE_REPOSITORY_PATH: Final = "tools/exp016_cslc_version_probe_v1"
VERSION_PROBE_SIZE_BYTES: Final = 456
VERSION_PROBE_SHA256: Final = (
    "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"
)
VERSION_PROBE_INTERPRETER_PATH: Final = "/usr/bin/dash"
VERSION_PROBE_INTERPRETER_SIZE_BYTES: Final = 129_784
VERSION_PROBE_INTERPRETER_SHA256: Final = (
    "86d31f6fb799e91fa21bad341484564510ca287703a16e9e46c53338776f4f42"
)

APPTAINER_PATH: Final = "/usr/bin/apptainer"
APPTAINER_SIZE_BYTES: Final = 47_876_784
APPTAINER_SHA256: Final = (
    "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583"
)
APPTAINER_VERSION_STDOUT: Final = b"1.5.1\n"
APPTAINER_BUILDCFG_STDOUT_SHA256: Final = (
    "445f295046cc3f2f9f2bff4a11b0510cc1278c419fb9b26951d2457c99394071"
)

CSLC_DRIVER_INTERNAL_PATH: Final = (
    "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver"
)
CSLC_DRIVER_SIZE_BYTES: Final = 117_616
CSLC_DRIVER_SHA256: Final = (
    "2e9df78a57195087745d02dd4df6ca8880976fa4634ed23ad358544643312e35"
)
CSLC_DRIVER_MODE_OCTAL: Final = "755"
EXPECTED_CSLC_VERSION_STDOUT: Final = b"CSL version 2.10 (Cerebras SDK)\n"

IN_SIF_PYTHON_PATH: Final = "/python/python-x86_64/bin/python"
IN_SIF_PYTHON_RESOLVED_PATH: Final = (
    "/cb/toolchains/buildroot/buildroot-all/main/202601080020-115-9c2a6e07/"
    "monolith/rootfs-x86_64/usr/bin/python3.11"
)
IN_SIF_PYTHON_SIZE_BYTES: Final = 28_448
IN_SIF_PYTHON_SHA256: Final = (
    "39803b35bcbcc580b50c12f32341a4fd61f0c389fa071f00a04c53d4f68773f7"
)
IN_SIF_PYTHON_MODE_OCTAL: Final = "755"

AUTHORIZATION_FALSE: Final = {
    "compile_promotion": False,
    "compiler_observation": False,
    "performance_claim": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "wse_launch": False,
}
EXPECTED_DEPENDENCIES: Final = {
    "iniconfig": "2.3.0",
    "numpy": "2.4.6",
    "packaging": "26.2",
    "pluggy": "1.6.0",
    "pygments": "2.20.0",
    "pytest": "9.1.1",
    "ruff": "0.16.0",
    "scipy": "1.17.1",
}

APPTAINER_DYNAMIC_CLOSURE: Final = (
    (
        "/lib/x86_64-linux-gnu/libc.so.6",
        2_125_328,
        "8db37cf3f2169f59a0f07ef1fea308c35656668c64c8ff294e1860f4121eb161",
    ),
    (
        "/lib/x86_64-linux-gnu/libseccomp.so.2",
        125_360,
        "b4d9140a7797ccf3ac14f5d9d579b64f157111662940cb8330c632b11a8cea8e",
    ),
    (
        "/lib64/ld-linux-x86-64.so.2",
        236_616,
        "cd4df4f3c7b83673d61189bf2eaebd33ca4f2853ab9772b8a25e025ef99b1e81",
    ),
)
APPTAINER_CONFIG_CLOSURE: Final = (
    (
        "/etc/apptainer/apptainer.conf",
        18_897,
        "cf5e096fb5407d32cf797b181b3b450aad4bc695044ee6fb4d5ffd8303c48c00",
    ),
    (
        "/etc/apptainer/capability.json",
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    (
        "/etc/apptainer/cgroups/cgroups.toml",
        3_709,
        "628df6b1100755183fafe1ce6280df8dcb0bb4c08b44e9d98af8a0fc24aa1836",
    ),
    (
        "/etc/apptainer/dmtcp-conf.yaml",
        1_046,
        "e9b58c4b7df51a4c6e1bf098876cc8c8c7731fb413d54f7daf70ab713719c616",
    ),
    (
        "/etc/apptainer/ecl.toml",
        1_904,
        "c8a61dc57868668478306c415cc41f490dbe01fb3f5a0d980278d5f766747b74",
    ),
    (
        "/etc/apptainer/global-pgp-public",
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    (
        "/etc/apptainer/network/00_bridge.conflist",
        601,
        "d8fc0b69e71a779d49a66495535b19992cfb5f7863e630c02efa7af1ee502551",
    ),
    (
        "/etc/apptainer/network/10_ptp.conflist",
        534,
        "9a3ea07e02b85e87c9a35851e27898ef2b7d75c5fc6b8daefc04396e3b3d3941",
    ),
    (
        "/etc/apptainer/network/20_ipvlan.conflist",
        513,
        "d0545b9c3e4c466c64a4b8e07a791971717a47f187c5efcc6ef614fdc67e0df7",
    ),
    (
        "/etc/apptainer/network/30_macvlan.conflist",
        515,
        "57e1fa8537a0dd7974d02c68e84e517f2150261b473dea93eada4c573006ae47",
    ),
    (
        "/etc/apptainer/network/40_fakeroot.conflist",
        539,
        "15ce24fd9d042b80567e9c4b423de568c77b933b313bc80e776dcdf6ed05987c",
    ),
    (
        "/etc/apptainer/nvliblist.conf",
        1_791,
        "24c3a31246c13b8926800d74592299233b5a93e4433d4f5ceeb9452c33b3821f",
    ),
    (
        "/etc/apptainer/remote.yaml",
        115,
        "f364c4f2bb6f5d8e890c9b244d143f168eac4037704bb322aa27011b79e1027d",
    ),
    (
        "/etc/apptainer/rocmliblist.conf",
        736,
        "80aa657a230af1de731304b17383bd9839d238b0ff715bf0923ca34a6ab4787e",
    ),
    (
        "/etc/apptainer/seccomp-profiles/default.json",
        12_024,
        "8576177e7fd3b5eea69cc03b37783612de6e6aa64dfa67ccac6b9535bee5db65",
    ),
)
APPTAINER_HELPER_CLOSURE: Final = (
    (
        "/usr/libexec/apptainer/bin/fuse-overlayfs",
        101_096,
        "451c2f82ff68f99151182836964c587534ed809e56920598d97b6eb74fe85b9b",
    ),
    (
        "/usr/libexec/apptainer/bin/fuse2fs",
        369_056,
        "1550ca7b04c87f3039a218f6514de71b1faeb529130d768ec809fa96d93bc227",
    ),
    (
        "/usr/libexec/apptainer/bin/gocryptfs",
        5_087_744,
        "8c1155ecbc963aae773880785d146b9a9f61065c5df1aeea95fc0e6782ff0acb",
    ),
    (
        "/usr/libexec/apptainer/bin/mksquashfs",
        383_608,
        "1ec10d5375102e0a36e888a617667191769e7fed776cbd1f8cb614ef4ae94d6c",
    ),
    (
        "/usr/libexec/apptainer/bin/proot",
        214_648,
        "c2c0c74857e4c4b8eac0e94272fe1ccabf98aa7da965a0bcb3faf5491f586dfd",
    ),
    (
        "/usr/libexec/apptainer/bin/squashfuse_ll",
        43_240,
        "6713c315a14ee62e1fcf6dfd31b998e34becd0f372cc4d81159668090f674939",
    ),
    (
        "/usr/libexec/apptainer/bin/starter",
        26_097_680,
        "fab089099a4b1208b651ded63dec18181b3df63a1cc264fa6d489b34417d11c3",
    ),
    (
        "/usr/libexec/apptainer/bin/unsquashfs",
        179_320,
        "5e697b41996e9a90fa9146b46b25c628419a2924a5d1d6974590c03afb7974c4",
    ),
    (
        "/usr/libexec/apptainer/cni/bandwidth",
        3_950_864,
        "ae37464f9f637193398cb354eb9dcfeb2d45d92e88e4a96404962f88139666ba",
    ),
    (
        "/usr/libexec/apptainer/cni/bridge",
        4_464_944,
        "f80ea3565cc7965449eebd76435d2a0892af7379af17246d504e35e2c633a844",
    ),
    (
        "/usr/libexec/apptainer/cni/dhcp",
        10_916_560,
        "18a75115ca0755fe989665d8bdd06e5d6bd04d7a897f3235457a23a84082855c",
    ),
    (
        "/usr/libexec/apptainer/cni/firewall",
        4_430_320,
        "12e64eec66dd479755c533085737bea015f3082527308dd58051b303f4f993bf",
    ),
    (
        "/usr/libexec/apptainer/cni/host-device",
        4_021_808,
        "f67096a636790a617577fe87098c672fc6030cbdf8dd39882bf98b86ee1de59c",
    ),
    (
        "/usr/libexec/apptainer/cni/host-local",
        3_348_208,
        "eac51193b9305551cdfedc63a261868f4eeb36fafd5d7cc8c275da78fa7dd558",
    ),
    (
        "/usr/libexec/apptainer/cni/ipvlan",
        4_107_760,
        "9b54fc686c84c6f00d19380b233f3e666055d36cd42bc00a9f80e4a407b6ca90",
    ),
    (
        "/usr/libexec/apptainer/cni/loopback",
        3_353_648,
        "221f5a1f62bd9fc07df2c8f78636e41b27df79c4eb876f92270403979e1a67aa",
    ),
    (
        "/usr/libexec/apptainer/cni/macvlan",
        4_140_560,
        "617e9b4dd59f35dd3870de74bc4776d276ae9b729c0e2362d6bb3a1f904ea44c",
    ),
    (
        "/usr/libexec/apptainer/cni/portmap",
        3_997_072,
        "d5107097e980d76824976d676d9b2950a7172866cac7fa5538031fc68e929475",
    ),
    (
        "/usr/libexec/apptainer/cni/ptp",
        4_284_592,
        "fbc442d6e867eb8a5948e95ecc921a3fd291b90edde26b0a7d12ff5e7dd38361",
    ),
    (
        "/usr/libexec/apptainer/cni/sbr",
        3_538_096,
        "22aaebb949717f2f8c8f33fb80933d1b075eb33b166de7e72fff661edf6f5bb2",
    ),
    (
        "/usr/libexec/apptainer/cni/static",
        2_905_552,
        "f083b7f9b5410f126903bf923f5c9232230d8176fee0e0a7b1d6d405e28f61c2",
    ),
    (
        "/usr/libexec/apptainer/cni/tuning",
        3_427_376,
        "c416b675fe7e1575ec6e634d98b3bd7ca4e54b0056a6abc62ff1600a0869895e",
    ),
    (
        "/usr/libexec/apptainer/cni/vlan",
        4_107_760,
        "8654e61c4889212f46292ea0ddf398a0bd15b21b264042e12f3f695778e4493b",
    ),
    (
        "/usr/libexec/apptainer/cni/vrf",
        3_652_784,
        "a0338937558984821eff8fd5e2a7ca34a889da96b2369fd4fd6d3ae3783e4537",
    ),
    (
        "/usr/libexec/apptainer/lib/offsetpreload.so",
        14_440,
        "fc68fb561a588fec81d89f01b131495711dadf485a96db823190249386fbbf93",
    ),
)

RECEIPT_NAME: Final = "exp016-g1l-receipt.json"
RECEIPT_DIGEST_NAME: Final = "exp016-g1l-receipt.sha256"
SOURCE_MANIFEST_SCHEMA: Final = "waferqeq.exp016.g1-source-manifest.v2"
SOURCE_MANIFEST_VERSION: Final = 2
SOURCE_MANIFEST_INVENTORY_SCOPE: Final = (
    "all-regular-workspace-files-except-dot-git-and-two-control-files-v1"
)
SOURCE_MANIFEST_MODE_SCOPE: Final = (
    "regular-file-mode-normalized-to-100755-if-any-execute-bit-else-100644-v1"
)
SOURCE_MANIFEST_RECORDS_SCOPE: Final = (
    "sha256-of-sorted-canonical-ascii-json-file-records-with-lf-v1"
)
PROBE_ORDER: Final = (
    "apptainer-version",
    "apptainer-buildcfg",
    "cslc-driver-hash",
    "cslc-driver-stat",
    "cslc-driver-version",
    "in-sif-python-hash",
    "in-sif-python-stat",
    "in-sif-python-resolve",
    "in-sif-python-identity",
)
MAX_RECEIPT_BYTES: Final = 8 * 1024 * 1024
MAX_STREAM_BYTES: Final = 1 * 1024 * 1024
MAX_RETAINED_STREAM_TOTAL_BYTES: Final = 16 * 1024 * 1024
MAX_SOURCE_MANIFEST_BYTES: Final = 4 * 1024 * 1024
MAX_SOURCE_FILE_BYTES: Final = 64 * 1024 * 1024
MAX_TCB_FILE_BYTES: Final = 4 * 1024 * 1024 * 1024
MAX_JSON_DEPTH: Final = 48
MAX_JSON_NODES: Final = 25_000
MAX_INTEGER_DIGITS: Final = 24
MAX_PROCESS_DURATION_NS: Final = 60_000_000_000

_HEX40: Final = re.compile(r"[0-9a-f]{40}")
_HEX64: Final = re.compile(r"[0-9a-f]{64}")
_MODE: Final = re.compile(r"0[0-7]{3}")
_RUN_NAME: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_UTC: Final = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z")

_RECEIPT_KEYS: Final = frozenset(
    {
        "attempt",
        "authorization",
        "contract",
        "dependencies",
        "errors",
        "exclusivity",
        "external_tcb",
        "host",
        "network",
        "outcome",
        "probes",
        "schema",
        "source",
        "version",
    }
)
_FILE_IDENTITY_KEYS: Final = frozenset(
    {
        "ctime_ns",
        "device",
        "gid",
        "inode",
        "mode_octal",
        "mtime_ns",
        "nlink",
        "path",
        "resolved_path",
        "sha256",
        "size_bytes",
        "stable",
        "uid",
    }
)
_PROCESS_KEYS: Final = frozenset(
    {
        "argv",
        "capture_complete",
        "cwd",
        "duration_ns",
        "ended_utc",
        "environment_sha256",
        "executable",
        "exit_status",
        "group_termination_attempted",
        "group_termination_result",
        "interruption_signal",
        "output_limit_exceeded",
        "started_utc",
        "stderr",
        "stdout",
        "timed_out",
    }
)
_STREAM_KEYS: Final = frozenset(
    {
        "captured_base64",
        "captured_bytes",
        "sha256",
        "total_bytes",
        "truncated",
    }
)


class ReceiptVerificationError(ValueError):
    """A G1-L receipt or local receipt file fails closed."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _reject(code: str, message: str) -> None:
    raise ReceiptVerificationError(code, message)


def canonical_json_bytes(value: object) -> bytes:
    """Return the canonical ASCII JSON representation without a trailing LF."""

    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise ReceiptVerificationError(
            "E106", "value is not canonical-JSON compatible"
        ) from error


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            _reject("E103", f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def _bounded_integer(token: str) -> int:
    if len(token.lstrip("-")) > MAX_INTEGER_DIGITS:
        _reject("E104", "JSON integer exceeds the digit limit")
    return int(token)


def _reject_float(token: str) -> None:
    _reject("E104", f"floating-point JSON is forbidden: {token}")


def _reject_constant(token: str) -> None:
    _reject("E104", f"non-finite JSON is forbidden: {token}")


def _check_json_budget(value: object) -> None:
    stack = [(value, 0)]
    nodes = 0
    while stack:
        current, depth = stack.pop()
        nodes += 1
        if nodes > MAX_JSON_NODES:
            _reject("E105", "receipt exceeds the JSON node limit")
        if depth > MAX_JSON_DEPTH:
            _reject("E105", "receipt exceeds the JSON depth limit")
        if type(current) is dict:
            stack.extend((item, depth + 1) for item in current.values())
        elif type(current) is list:
            stack.extend((item, depth + 1) for item in current)


def _object(value: object, context: str) -> dict[str, object]:
    if type(value) is not dict:
        _reject("E200", f"{context} is not exactly an object")
    return value


def _array(value: object, context: str) -> list[object]:
    if type(value) is not list:
        _reject("E200", f"{context} is not exactly an array")
    return value


def _exact_keys(
    value: object,
    expected: frozenset[str] | set[str],
    context: str,
) -> dict[str, object]:
    record = _object(value, context)
    observed = frozenset(record)
    expected_set = frozenset(expected)
    if observed != expected_set:
        _reject(
            "E201",
            f"{context} fields differ; "
            f"missing={sorted(expected_set - observed)!r}, "
            f"unexpected={sorted(observed - expected_set)!r}",
        )
    return record


def _text(value: object, context: str, *, nonempty: bool = False) -> str:
    if type(value) is not str or (nonempty and not value):
        _reject("E202", f"{context} is not valid text")
    return value


def _boolean(value: object, context: str) -> bool:
    if type(value) is not bool:
        _reject("E202", f"{context} is not Boolean")
    return value


def _integer(value: object, context: str, *, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        _reject("E202", f"{context} is not an integer >= {minimum}")
    return value


def _hex(
    value: object,
    context: str,
    *,
    pattern: re.Pattern[str] = _HEX64,
) -> str:
    text = _text(value, context)
    if pattern.fullmatch(text) is None:
        _reject("E202", f"{context} is not a lowercase hexadecimal identity")
    return text


def _timestamp(value: object, context: str) -> datetime:
    text = _text(value, context)
    if _UTC.fullmatch(text) is None:
        _reject("E202", f"{context} is not canonical microsecond UTC")
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError as error:
        raise ReceiptVerificationError(
            "E202", f"{context} is not a real UTC timestamp"
        ) from error


def _absolute_posix_path(value: object, context: str) -> str:
    text = _text(value, context, nonempty=True)
    path = PurePosixPath(text)
    if (
        not path.is_absolute()
        or ".." in path.parts
        or str(path) != text
        or "\x00" in text
    ):
        _reject("E203", f"{context} is not a canonical absolute POSIX path")
    return text


def _file_identity(
    raw: object,
    context: str,
    *,
    expected_path: str | None = None,
    expected_resolved_path: str | None = None,
    expected_size: int | None = None,
    expected_sha256: str | None = None,
    expected_mode: str | None = None,
) -> dict[str, object]:
    value = _exact_keys(raw, _FILE_IDENTITY_KEYS, context)
    path = _absolute_posix_path(value["path"], f"{context}.path")
    resolved_path = _absolute_posix_path(
        value["resolved_path"], f"{context}.resolved_path"
    )
    for name in ("ctime_ns", "device", "gid", "mtime_ns", "size_bytes", "uid"):
        _integer(value[name], f"{context}.{name}")
    _integer(value["inode"], f"{context}.inode", minimum=1)
    _integer(value["nlink"], f"{context}.nlink", minimum=1)
    mode = _text(value["mode_octal"], f"{context}.mode_octal")
    if _MODE.fullmatch(mode) is None:
        _reject("E401", f"{context}.mode_octal differs")
    if int(mode, 8) & 0o022:
        _reject("E401", f"{context} is group/other writable")
    digest = _hex(value["sha256"], f"{context}.sha256")
    if _boolean(value["stable"], f"{context}.stable") is not True:
        _reject("E401", f"{context} was not stable")
    if expected_path is not None and path != expected_path:
        _reject("E402", f"{context}.path differs")
    if expected_resolved_path is not None and resolved_path != expected_resolved_path:
        _reject("E402", f"{context}.resolved_path differs")
    if expected_size is not None and value["size_bytes"] != expected_size:
        _reject("E402", f"{context}.size_bytes differs")
    if expected_sha256 is not None and digest != expected_sha256:
        _reject("E402", f"{context}.sha256 differs")
    if expected_mode is not None and mode != expected_mode:
        _reject("E402", f"{context}.mode_octal differs")
    return value


def _stream(raw: object, context: str) -> bytes:
    value = _exact_keys(raw, _STREAM_KEYS, context)
    encoded = _text(value["captured_base64"], f"{context}.captured_base64")
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ReceiptVerificationError(
            "E410", f"{context} contains invalid base64"
        ) from error
    captured = _integer(value["captured_bytes"], f"{context}.captured_bytes")
    total = _integer(value["total_bytes"], f"{context}.total_bytes")
    if len(payload) > MAX_STREAM_BYTES:
        _reject("E410", f"{context} exceeds the frozen stream limit")
    if captured != len(payload) or total != len(payload):
        _reject("E410", f"{context} byte counts differ")
    if _boolean(value["truncated"], f"{context}.truncated"):
        _reject("E410", f"{context} is truncated")
    if (
        _hex(value["sha256"], f"{context}.sha256")
        != hashlib.sha256(payload).hexdigest()
    ):
        _reject("E410", f"{context}.sha256 differs")
    return payload


def _process(
    raw: object,
    context: str,
    *,
    expected_argv: tuple[str, ...] | None = None,
    expected_executable: str | None = None,
    expected_cwd: str | None = None,
    expected_environment_sha256: str | None = None,
    earliest: datetime | None = None,
    latest: datetime | None = None,
    expected_stdout: bytes | None = None,
    expected_stdout_sha256: str | None = None,
) -> dict[str, object]:
    value = _exact_keys(raw, _PROCESS_KEYS, context)
    raw_argv = _array(value["argv"], f"{context}.argv")
    if any(type(item) is not str or not item for item in raw_argv):
        _reject("E420", f"{context}.argv contains invalid arguments")
    argv = tuple(raw_argv)
    executable = _absolute_posix_path(value["executable"], f"{context}.executable")
    cwd = _absolute_posix_path(value["cwd"], f"{context}.cwd")
    environment_sha256 = _hex(
        value["environment_sha256"],
        f"{context}.environment_sha256",
    )
    duration = _integer(value["duration_ns"], f"{context}.duration_ns")
    if duration > MAX_PROCESS_DURATION_NS:
        _reject("E420", f"{context} exceeds the frozen deadline")
    started = _timestamp(value["started_utc"], f"{context}.started_utc")
    ended = _timestamp(value["ended_utc"], f"{context}.ended_utc")
    if ended < started:
        _reject("E420", f"{context} timestamps are reversed")
    if earliest is not None and started < earliest:
        _reject("E420", f"{context} starts before the attempt")
    if latest is not None and ended > latest:
        _reject("E420", f"{context} ends after the attempt")
    if _integer(value["exit_status"], f"{context}.exit_status") != 0:
        _reject("E420", f"{context}.exit_status is not zero")
    if _boolean(value["capture_complete"], f"{context}.capture_complete") is not True:
        _reject("E420", f"{context} capture is incomplete")
    if _boolean(value["timed_out"], f"{context}.timed_out"):
        _reject("E420", f"{context} timed out")
    if _boolean(value["output_limit_exceeded"], f"{context}.output_limit_exceeded"):
        _reject("E420", f"{context} exceeded its output limit")
    if _boolean(
        value["group_termination_attempted"],
        f"{context}.group_termination_attempted",
    ):
        _reject("E420", f"{context} required forced group termination")
    if value["group_termination_result"] != "not-needed":
        _reject("E420", f"{context}.group_termination_result differs")
    if value["interruption_signal"] is not None:
        _reject("E420", f"{context}.interruption_signal is not null")
    stdout = _stream(value["stdout"], f"{context}.stdout")
    stderr = _stream(value["stderr"], f"{context}.stderr")
    if stderr != b"":
        _reject("E420", f"{context}.stderr is not empty")
    if expected_argv is not None and argv != expected_argv:
        _reject("E421", f"{context}.argv differs")
    if expected_executable is not None and executable != expected_executable:
        _reject("E421", f"{context}.executable differs")
    if expected_cwd is not None and cwd != expected_cwd:
        _reject("E421", f"{context}.cwd differs")
    if (
        expected_environment_sha256 is not None
        and environment_sha256 != expected_environment_sha256
    ):
        _reject("E421", f"{context}.environment_sha256 differs")
    if expected_stdout is not None and stdout != expected_stdout:
        _reject("E421", f"{context}.stdout differs")
    if (
        expected_stdout_sha256 is not None
        and hashlib.sha256(stdout).hexdigest() != expected_stdout_sha256
    ):
        _reject("E421", f"{context}.stdout digest differs")
    return value


def _retained_stream(raw: object, context: str) -> None:
    value = _exact_keys(raw, _STREAM_KEYS, context)
    encoded = _text(value["captured_base64"], f"{context}.captured_base64")
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ReceiptVerificationError(
            "E410", f"{context} contains invalid base64"
        ) from error
    captured = _integer(value["captured_bytes"], f"{context}.captured_bytes")
    total = _integer(value["total_bytes"], f"{context}.total_bytes")
    truncated = _boolean(value["truncated"], f"{context}.truncated")
    digest = _hex(value["sha256"], f"{context}.sha256")
    if (
        captured != len(payload)
        or captured > MAX_STREAM_BYTES
        or total < captured
        or total > MAX_RETAINED_STREAM_TOTAL_BYTES
        or truncated is not (total > captured)
    ):
        _reject("E410", f"{context} retained stream bounds differ")
    if not truncated and digest != hashlib.sha256(payload).hexdigest():
        _reject("E410", f"{context}.sha256 differs")


def _retained_process(
    raw: object,
    context: str,
    *,
    campaign_root: str,
    environment_sha256: str,
    earliest: datetime,
    latest: datetime,
) -> None:
    value = _exact_keys(raw, _PROCESS_KEYS, context)
    argv = _array(value["argv"], f"{context}.argv")
    if not argv or any(type(item) is not str or not item for item in argv):
        _reject("E420", f"{context}.argv contains invalid arguments")
    if _absolute_posix_path(value["cwd"], f"{context}.cwd") != campaign_root:
        _reject("E421", f"{context}.cwd differs")
    _absolute_posix_path(value["executable"], f"{context}.executable")
    if (
        _hex(value["environment_sha256"], f"{context}.environment_sha256")
        != environment_sha256
    ):
        _reject("E421", f"{context}.environment_sha256 differs")
    _integer(value["duration_ns"], f"{context}.duration_ns")
    started = _timestamp(value["started_utc"], f"{context}.started_utc")
    ended = _timestamp(value["ended_utc"], f"{context}.ended_utc")
    if ended < started or started < earliest or ended > latest:
        _reject("E420", f"{context} timestamps escape the attempt")
    exit_status = value["exit_status"]
    if exit_status is not None and type(exit_status) is not int:
        _reject("E420", f"{context}.exit_status is invalid")
    interruption_signal = value["interruption_signal"]
    if interruption_signal is not None and (
        type(interruption_signal) is not int
        or interruption_signal not in {signal.SIGINT, signal.SIGTERM}
    ):
        _reject("E420", f"{context}.interruption_signal is invalid")
    for field in (
        "capture_complete",
        "group_termination_attempted",
        "output_limit_exceeded",
        "timed_out",
    ):
        _boolean(value[field], f"{context}.{field}")
    _text(
        value["group_termination_result"],
        f"{context}.group_termination_result",
        nonempty=True,
    )
    _retained_stream(value["stdout"], f"{context}.stdout")
    _retained_stream(value["stderr"], f"{context}.stderr")


def _environment_sha256(campaign_root: str) -> str:
    environment = {
        "APPTAINER_CACHEDIR": f"{campaign_root}/apptainer-cache",
        "APPTAINER_TMPDIR": f"{campaign_root}/apptainer-tmp",
        "HOME": f"{campaign_root}/home",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "TZ": "UTC",
    }
    return hashlib.sha256(canonical_json_bytes(environment)).hexdigest()


def _validate_attempt(
    value: dict[str, object],
) -> tuple[datetime, datetime, str, str]:
    attempt = _exact_keys(
        value["attempt"],
        {
            "campaign_root",
            "campaign_root_mode_octal",
            "ended_utc",
            "freshly_created",
            "one_shot_claim",
            "qualification_class",
            "run_name",
            "started_utc",
        },
        "attempt",
    )
    run_name = _text(attempt["run_name"], "attempt.run_name")
    if _RUN_NAME.fullmatch(run_name) is None:
        _reject("E301", "attempt.run_name is unsafe")
    if attempt["qualification_class"] != QUALIFICATION_CLASS:
        _reject("E301", "attempt.qualification_class differs")
    campaign_root = _absolute_posix_path(
        attempt["campaign_root"],
        "attempt.campaign_root",
    )
    if PurePosixPath(campaign_root).name != run_name:
        _reject("E301", "attempt.campaign_root does not end in run_name")
    if attempt["campaign_root_mode_octal"] != "0700":
        _reject("E301", "attempt.campaign_root_mode_octal differs")
    if _boolean(attempt["freshly_created"], "attempt.freshly_created") is not True:
        _reject("E301", "attempt was not freshly created")
    claim = _exact_keys(
        attempt["one_shot_claim"],
        {"mode_octal", "path", "sha256", "size_bytes"},
        "attempt.one_shot_claim",
    )
    claim_payload = f"waferqeq-exp016-g1l-attempt-v1 {run_name}\n".encode("ascii")
    if (
        claim["path"] != f"{campaign_root}/attempt.claim"
        or claim["mode_octal"] != "0600"
        or claim["size_bytes"] != len(claim_payload)
        or claim["sha256"] != hashlib.sha256(claim_payload).hexdigest()
    ):
        _reject("E301", "attempt.one_shot_claim differs")
    started = _timestamp(attempt["started_utc"], "attempt.started_utc")
    ended = _timestamp(attempt["ended_utc"], "attempt.ended_utc")
    if ended < started:
        _reject("E301", "attempt timestamps are reversed")
    return started, ended, campaign_root, _environment_sha256(campaign_root)


def _validate_contract(
    raw: object, repository_root: str | None = None
) -> dict[str, object]:
    contract = _exact_keys(
        raw,
        {"mode_octal", "path", "resolved_path", "sha256", "size_bytes"},
        "contract",
    )
    if contract["path"] != FROZEN_CONTRACT_REPOSITORY_PATH:
        _reject("E305", "contract.path differs")
    if contract["mode_octal"] not in {"0444", "0644"}:
        _reject("E305", "contract.mode_octal differs")
    resolved = _absolute_posix_path(
        contract["resolved_path"],
        "contract.resolved_path",
    )
    if (
        repository_root is not None
        and resolved != f"{repository_root}/{FROZEN_CONTRACT_REPOSITORY_PATH}"
    ):
        _reject("E305", "contract.resolved_path differs")
    _hex(contract["sha256"], "contract.sha256")
    _integer(contract["size_bytes"], "contract.size_bytes", minimum=1)
    return contract


def _validate_outcome_and_authorization(
    value: dict[str, object],
) -> bool:
    outcome = _exact_keys(
        value["outcome"],
        {"g1l_qualified", "next_gate", "reason_codes", "status"},
        "outcome",
    )
    status = _text(outcome["status"], "outcome.status")
    qualified = _boolean(outcome["g1l_qualified"], "outcome.g1l_qualified")
    if outcome["next_gate"] != NEXT_GATE:
        _reject("E302", "outcome.next_gate differs")
    reasons = _array(outcome["reason_codes"], "outcome.reason_codes")
    if any(type(item) is not str or not item for item in reasons):
        _reject("E302", "outcome.reason_codes contains an invalid code")
    errors = _array(value["errors"], "errors")
    for index, raw_error in enumerate(errors):
        error = _exact_keys(
            raw_error,
            {"code", "message", "step"},
            f"errors[{index}]",
        )
        for name in ("code", "message", "step"):
            _text(error[name], f"errors[{index}].{name}", nonempty=True)
    if errors and reasons != [error["code"] for error in errors]:
        _reject("E302", "outcome.reason_codes do not bind errors")
    authorization = _exact_keys(
        value["authorization"],
        frozenset(AUTHORIZATION_FALSE),
        "authorization",
    )
    for name in AUTHORIZATION_FALSE:
        if _boolean(authorization[name], f"authorization.{name}") is not False:
            _reject("E303", f"authorization.{name} is not false")
    if authorization != AUTHORIZATION_FALSE:
        _reject("E303", "science authorization boundary differs")
    if status == PASS_STATUS:
        if not qualified or reasons or errors:
            _reject("E302", "passing outcome flags differ")
        return True
    if status != FAIL_STATUS:
        _reject("E302", "outcome.status differs")
    if qualified or not reasons or not errors:
        _reject("E302", "failure outcome flags differ")
    for name in (
        "dependencies",
        "exclusivity",
        "external_tcb",
        "host",
        "network",
        "source",
    ):
        if value[name] is not None and type(value[name]) is not dict:
            _reject("E302", f"failure receipt field {name} is not object-or-null")
    return False


def _validate_source(raw: object) -> tuple[dict[str, object], str]:
    source = _exact_keys(
        raw,
        {
            "clean",
            "exact_tags",
            "g0_is_ancestor",
            "g0_parent_commit",
            "g0_parent_tag",
            "g1l_contract_manifest_record",
            "head",
            "origin",
            "parent_g1_is_ancestor",
            "parent_g1_source_commit",
            "parent_g1_source_tag",
            "parent_g1_source_tag_object",
            "repository_root",
            "requested_source_tag",
            "source_gate_contract_path",
            "source_gate_contract_sha256",
            "source_gate_receipt_sha256",
            "source_gate_status",
            "source_manifest_entry_count",
            "source_manifest_path",
            "source_manifest_records_sha256",
            "source_manifest_sha256",
            "source_manifest_size_bytes",
            "source_manifest_workspace_equal",
            "source_tag_object",
            "source_tag_points_to_head",
            "tree",
        },
        "source",
    )
    if _boolean(source["clean"], "source.clean") is not True:
        _reject("E310", "source is dirty")
    if _boolean(source["g0_is_ancestor"], "source.g0_is_ancestor") is not True:
        _reject("E310", "G0 is not an ancestor")
    if source["g0_parent_commit"] != G0_PARENT_COMMIT:
        _reject("E310", "source.g0_parent_commit differs")
    if source["g0_parent_tag"] != G0_PARENT_TAG:
        _reject("E310", "source.g0_parent_tag differs")
    contract_record = _exact_keys(
        source["g1l_contract_manifest_record"],
        {"mode", "path", "sha256", "size_bytes"},
        "source.g1l_contract_manifest_record",
    )
    if (
        contract_record["mode"] != "100644"
        or contract_record["path"] != FROZEN_CONTRACT_REPOSITORY_PATH
    ):
        _reject("E310", "source G1-L contract manifest record differs")
    _hex(
        contract_record["sha256"],
        "source.g1l_contract_manifest_record.sha256",
    )
    _integer(
        contract_record["size_bytes"],
        "source.g1l_contract_manifest_record.size_bytes",
        minimum=1,
    )
    _hex(source["head"], "source.head", pattern=_HEX40)
    _hex(source["tree"], "source.tree", pattern=_HEX40)
    _hex(source["source_tag_object"], "source.source_tag_object", pattern=_HEX40)
    if source["origin"] != EXPECTED_ORIGIN:
        _reject("E310", "source.origin differs")
    if (
        _boolean(
            source["parent_g1_is_ancestor"],
            "source.parent_g1_is_ancestor",
        )
        is not True
        or source["parent_g1_source_commit"] != PARENT_G1_SOURCE_COMMIT
        or source["parent_g1_source_tag"] != PARENT_G1_SOURCE_TAG
        or source["parent_g1_source_tag_object"] != PARENT_G1_SOURCE_TAG_OBJECT
    ):
        _reject("E310", "source parent G1-S custody differs")
    repository_root = _absolute_posix_path(
        source["repository_root"], "source.repository_root"
    )
    tag = _text(
        source["requested_source_tag"],
        "source.requested_source_tag",
        nonempty=True,
    )
    if tag != EXPECTED_SOURCE_TAG:
        _reject("E310", "source tag differs")
    if (
        _boolean(
            source["source_tag_points_to_head"],
            "source.source_tag_points_to_head",
        )
        is not True
    ):
        _reject("E310", "source tag does not point to HEAD")
    if source["exact_tags"] != [tag]:
        _reject("E310", "source exact-tag set differs")
    if (
        source["source_gate_status"] != "qualified"
        or source["source_gate_contract_path"] != SOURCE_GATE_CONTRACT_REPOSITORY_PATH
        or source["source_manifest_path"] != SOURCE_MANIFEST_REPOSITORY_PATH
        or _boolean(
            source["source_manifest_workspace_equal"],
            "source.source_manifest_workspace_equal",
        )
        is not True
    ):
        _reject("E310", "source G1-S control binding differs")
    for field in (
        "source_gate_contract_sha256",
        "source_gate_receipt_sha256",
        "source_manifest_records_sha256",
        "source_manifest_sha256",
    ):
        _hex(source[field], f"source.{field}")
    _integer(
        source["source_manifest_entry_count"],
        "source.source_manifest_entry_count",
        minimum=1,
    )
    _integer(
        source["source_manifest_size_bytes"],
        "source.source_manifest_size_bytes",
        minimum=1,
    )
    return source, repository_root


def _validate_host(raw: object) -> None:
    host = _exact_keys(
        raw,
        {
            "architecture",
            "hostname",
            "os_id",
            "os_release_sha256",
            "os_version_id",
            "python",
            "python_executable",
            "uid",
        },
        "host",
    )
    expected = {
        "architecture": EXPECTED_ARCHITECTURE,
        "os_id": EXPECTED_OS_ID,
        "os_release_sha256": EXPECTED_OS_RELEASE_SHA256,
        "os_version_id": EXPECTED_OS_VERSION_ID,
        "python": EXPECTED_HOST_PYTHON,
    }
    for name, expected_value in expected.items():
        if host[name] != expected_value:
            _reject("E320", f"host.{name} differs")
    _text(host["hostname"], "host.hostname", nonempty=True)
    _absolute_posix_path(host["python_executable"], "host.python_executable")
    _integer(host["uid"], "host.uid")


def _validate_census(raw: object, context: str) -> None:
    rows = _array(raw, context)
    seen: set[int] = set()
    ordering: list[tuple[int, int]] = []
    for index, raw_row in enumerate(rows):
        row_context = f"{context}[{index}]"
        row = _exact_keys(
            raw_row,
            {"cgroup", "comm", "gid", "pid", "ppid", "start_ticks", "uid"},
            row_context,
        )
        pid = _integer(row["pid"], f"{row_context}.pid", minimum=1)
        if pid in seen:
            _reject("E330", f"{context} repeats a PID")
        seen.add(pid)
        _integer(row["ppid"], f"{row_context}.ppid")
        _integer(row["uid"], f"{row_context}.uid")
        _integer(row["gid"], f"{row_context}.gid")
        start_ticks = _integer(
            row["start_ticks"],
            f"{row_context}.start_ticks",
        )
        _text(row["cgroup"], f"{row_context}.cgroup", nonempty=True)
        _text(row["comm"], f"{row_context}.comm", nonempty=True)
        ordering.append((pid, start_ticks))
    if ordering != sorted(ordering):
        _reject("E330", f"{context} is not canonically ordered")


def _validate_exclusivity(
    raw: object,
    *,
    campaign_root: str,
    earliest: datetime,
    latest: datetime,
) -> None:
    exclusivity = _exact_keys(
        raw,
        {
            "cleanup_verified",
            "lock_acquired",
            "lock_path",
            "monitor",
            "post_census",
            "pre_census",
            "unexpected_post",
            "unexpected_pre",
        },
        "exclusivity",
    )
    if _boolean(exclusivity["lock_acquired"], "exclusivity.lock_acquired") is not True:
        _reject("E330", "exclusive lock was not acquired")
    if (
        _boolean(exclusivity["cleanup_verified"], "exclusivity.cleanup_verified")
        is not True
    ):
        _reject("E330", "process cleanup was not verified")
    lock_path = _absolute_posix_path(exclusivity["lock_path"], "exclusivity.lock_path")
    expected_lock = str(PurePosixPath(campaign_root).parent / "compiler-simulator.lock")
    if lock_path != expected_lock:
        _reject("E330", "exclusive lock path differs")
    monitor = _exact_keys(
        exclusivity["monitor"],
        {
            "ended_utc",
            "interval_milliseconds",
            "read_errors",
            "sample_count",
            "started_utc",
            "thread_terminated",
            "unexpected",
            "unexpected_overflow",
        },
        "exclusivity.monitor",
    )
    monitor_started = _timestamp(
        monitor["started_utc"],
        "exclusivity.monitor.started_utc",
    )
    monitor_ended = _timestamp(
        monitor["ended_utc"],
        "exclusivity.monitor.ended_utc",
    )
    if (
        monitor_started < earliest
        or monitor_ended > latest
        or monitor_ended < monitor_started
    ):
        _reject("E330", "exclusivity monitor timestamps escape the attempt")
    if (
        monitor["interval_milliseconds"] != 50
        or _integer(
            monitor["sample_count"],
            "exclusivity.monitor.sample_count",
            minimum=1,
        )
        < 1
        or monitor["read_errors"] != []
        or _boolean(
            monitor["thread_terminated"],
            "exclusivity.monitor.thread_terminated",
        )
        is not True
        or monitor["unexpected"] != []
        or _boolean(
            monitor["unexpected_overflow"],
            "exclusivity.monitor.unexpected_overflow",
        )
        is not False
    ):
        _reject("E330", "continuous exclusivity monitor differs")
    _validate_census(exclusivity["pre_census"], "exclusivity.pre_census")
    _validate_census(exclusivity["post_census"], "exclusivity.post_census")
    if exclusivity["unexpected_pre"] != []:
        _reject("E330", "unexpected pre-existing experiment process detected")
    if exclusivity["unexpected_post"] != []:
        _reject("E330", "unexpected post-run experiment process detected")


def _validate_network(raw: object) -> None:
    network = _exact_keys(
        raw,
        {
            "endpoint_aliases_present",
            "endpoint_keys_present",
            "post",
            "pre",
        },
        "network",
    )
    if network["endpoint_keys_present"] != []:
        _reject("E340", "forbidden endpoint environment key is present")
    if network["endpoint_aliases_present"] != []:
        _reject("E340", "forbidden endpoint environment alias is present")
    expected_paths = {
        "ipv4_route": "/proc/net/route",
        "ipv6_route": "/proc/net/ipv6_route",
        "net_dev": "/proc/net/dev",
        "resolv_conf": "/etc/resolv.conf",
    }
    for phase in ("pre", "post"):
        records = _exact_keys(
            network[phase], frozenset(expected_paths), f"network.{phase}"
        )
        for name, expected_path in expected_paths.items():
            context = f"network.{phase}.{name}"
            item = _exact_keys(
                records[name],
                {"path", "resolved_path", "sha256", "size_bytes"},
                context,
            )
            if _absolute_posix_path(item["path"], f"{context}.path") != expected_path:
                _reject("E340", f"{context}.path differs")
            _absolute_posix_path(item["resolved_path"], f"{context}.resolved_path")
            _hex(item["sha256"], f"{context}.sha256")
            size_bytes = _integer(
                item["size_bytes"],
                f"{context}.size_bytes",
            )
            if name != "resolv_conf" and size_bytes == 0:
                _reject("E340", f"{context} snapshot is empty")


def _validate_dependencies(raw: object) -> None:
    dependencies = _exact_keys(
        raw, {"installed_versions", "lock_files"}, "dependencies"
    )
    if dependencies["installed_versions"] != EXPECTED_DEPENDENCIES:
        _reject("E350", "installed dependency versions differ")
    lock_files = _array(dependencies["lock_files"], "dependencies.lock_files")
    expected_paths = {
        "requirements/linux-py312-dev-formal.txt",
        "requirements/linux-py312-runtime-constraints.txt",
    }
    observed: set[str] = set()
    for index, raw_lock in enumerate(lock_files):
        context = f"dependencies.lock_files[{index}]"
        lock = _exact_keys(raw_lock, {"path", "sha256", "size_bytes"}, context)
        path = _text(lock["path"], f"{context}.path", nonempty=True)
        if (
            PurePosixPath(path).is_absolute()
            or ".." in PurePosixPath(path).parts
            or PurePosixPath(path).as_posix() != path
        ):
            _reject("E350", f"{context}.path is unsafe")
        if path in observed:
            _reject("E350", "dependency lock-file path is repeated")
        observed.add(path)
        _hex(lock["sha256"], f"{context}.sha256")
        _integer(lock["size_bytes"], f"{context}.size_bytes", minimum=1)
    if observed != expected_paths:
        _reject("E350", "dependency lock-file paths differ")


def _validate_exact_closure(
    raw: object,
    expected: tuple[tuple[str, int, str], ...],
    context: str,
) -> None:
    files = _array(raw, context)
    expected_map = {path: (size_bytes, sha256) for path, size_bytes, sha256 in expected}
    if len(files) != len(expected_map):
        _reject("E440", f"{context} file count differs")
    observed_paths: list[str] = []
    for index, raw_file in enumerate(files):
        item_context = f"{context}[{index}]"
        identity = _file_identity(raw_file, item_context)
        path = str(identity["path"])
        observed_paths.append(path)
        expected_identity = expected_map.get(path)
        if expected_identity is None:
            _reject("E440", f"{item_context}.path is not in the frozen closure")
        expected_size, expected_sha256 = expected_identity
        if (
            identity["size_bytes"] != expected_size
            or identity["sha256"] != expected_sha256
        ):
            _reject("E440", f"{item_context} identity differs")
    if observed_paths != sorted(expected_map):
        _reject("E440", f"{context} is not the exact sorted frozen closure")


def _validate_external_tcb(
    raw: object,
    repository_root: str,
    *,
    campaign_root: str,
    environment_sha256: str,
    earliest: datetime,
    latest: datetime,
) -> dict[str, dict[str, object]]:
    def validate_process(
        raw_process: object,
        context: str,
        **expectations: object,
    ) -> dict[str, object]:
        return _process(
            raw_process,
            context,
            expected_cwd=campaign_root,
            expected_environment_sha256=environment_sha256,
            earliest=earliest,
            latest=latest,
            **expectations,
        )

    tcb = _exact_keys(
        raw,
        {
            "apptainer",
            "cs_python",
            "cslc",
            "in_sif",
            "sdk_debug_shell",
            "sdk_directory",
            "sdk_sif",
            "version_probe",
            "version_probe_interpreter",
            "version_probe_process",
        },
        "external_tcb",
    )
    sdk_directory = _exact_keys(
        tcb["sdk_directory"],
        {"path", "sif_candidates"},
        "external_tcb.sdk_directory",
    )
    if sdk_directory != {
        "path": SDK_DIRECTORY,
        "sif_candidates": [SDK_SIF_NAME],
    }:
        _reject("E430", "SDK directory or exact SIF candidate set differs")

    _file_identity(
        tcb["sdk_sif"],
        "external_tcb.sdk_sif",
        expected_path=SDK_SIF_PATH,
        expected_resolved_path=SDK_SIF_PATH,
        expected_size=SDK_SIF_SIZE_BYTES,
        expected_sha256=SDK_SIF_SHA256,
        expected_mode="0755",
    )
    cslc = _file_identity(
        tcb["cslc"],
        "external_tcb.cslc",
        expected_path=CSLC_PATH,
        expected_resolved_path=CSLC_PATH,
        expected_size=CSLC_SIZE_BYTES,
        expected_sha256=CSLC_SHA256,
        expected_mode="0755",
    )
    _file_identity(
        tcb["cs_python"],
        "external_tcb.cs_python",
        expected_path=CS_PYTHON_PATH,
        expected_resolved_path=CS_PYTHON_PATH,
        expected_size=CS_PYTHON_SIZE_BYTES,
        expected_sha256=CS_PYTHON_SHA256,
        expected_mode="0755",
    )
    _file_identity(
        tcb["sdk_debug_shell"],
        "external_tcb.sdk_debug_shell",
        expected_path=SDK_DEBUG_SHELL_PATH,
        expected_resolved_path=SDK_DEBUG_SHELL_PATH,
        expected_size=SDK_DEBUG_SHELL_SIZE_BYTES,
        expected_sha256=SDK_DEBUG_SHELL_SHA256,
        expected_mode="0755",
    )
    probe_path = f"{repository_root}/{VERSION_PROBE_REPOSITORY_PATH}"
    probe = _file_identity(
        tcb["version_probe"],
        "external_tcb.version_probe",
        expected_path=probe_path,
        expected_resolved_path=probe_path,
        expected_size=VERSION_PROBE_SIZE_BYTES,
        expected_sha256=VERSION_PROBE_SHA256,
        expected_mode="0755",
    )
    if (probe["device"], probe["inode"]) == (cslc["device"], cslc["inode"]):
        _reject("E430", "version probe and cslc are the same inode")
    _file_identity(
        tcb["version_probe_interpreter"],
        "external_tcb.version_probe_interpreter",
        expected_path=VERSION_PROBE_INTERPRETER_PATH,
        expected_resolved_path=VERSION_PROBE_INTERPRETER_PATH,
        expected_size=VERSION_PROBE_INTERPRETER_SIZE_BYTES,
        expected_sha256=VERSION_PROBE_INTERPRETER_SHA256,
        expected_mode="0755",
    )
    version_probe_process = validate_process(
        tcb["version_probe_process"],
        "external_tcb.version_probe_process",
        expected_argv=("cslc-version-probe", "--version"),
        expected_executable=str(probe["resolved_path"]),
        expected_stdout=EXPECTED_CSLC_VERSION_STDOUT,
    )

    apptainer = _exact_keys(
        tcb["apptainer"],
        {
            "buildcfg_process",
            "config_files",
            "dynamic_libraries",
            "executable",
            "helper_files",
            "version_process",
        },
        "external_tcb.apptainer",
    )
    apptainer_executable = _file_identity(
        apptainer["executable"],
        "external_tcb.apptainer.executable",
        expected_path=APPTAINER_PATH,
        expected_resolved_path=APPTAINER_PATH,
        expected_size=APPTAINER_SIZE_BYTES,
        expected_sha256=APPTAINER_SHA256,
        expected_mode="0755",
    )
    apptainer_version_process = validate_process(
        apptainer["version_process"],
        "external_tcb.apptainer.version_process",
        expected_argv=("apptainer", "version"),
        expected_executable=str(apptainer_executable["resolved_path"]),
        expected_stdout=APPTAINER_VERSION_STDOUT,
    )
    apptainer_buildcfg_process = validate_process(
        apptainer["buildcfg_process"],
        "external_tcb.apptainer.buildcfg_process",
        expected_argv=("apptainer", "buildcfg"),
        expected_executable=str(apptainer_executable["resolved_path"]),
        expected_stdout_sha256=APPTAINER_BUILDCFG_STDOUT_SHA256,
    )
    _validate_exact_closure(
        apptainer["config_files"],
        APPTAINER_CONFIG_CLOSURE,
        "external_tcb.apptainer.config_files",
    )
    _validate_exact_closure(
        apptainer["helper_files"],
        APPTAINER_HELPER_CLOSURE,
        "external_tcb.apptainer.helper_files",
    )
    _validate_exact_closure(
        apptainer["dynamic_libraries"],
        APPTAINER_DYNAMIC_CLOSURE,
        "external_tcb.apptainer.dynamic_libraries",
    )

    in_sif = _exact_keys(
        tcb["in_sif"],
        {
            "driver_hash_process",
            "driver_path",
            "driver_sha256",
            "driver_size_bytes",
            "driver_stat_process",
            "python_hash_process",
            "python_path",
            "python_resolve_process",
            "python_resolved_path",
            "python_sha256",
            "python_size_bytes",
            "python_stat_process",
            "python_version_process",
        },
        "external_tcb.in_sif",
    )
    exact_in_sif = {
        "driver_path": CSLC_DRIVER_INTERNAL_PATH,
        "driver_sha256": CSLC_DRIVER_SHA256,
        "driver_size_bytes": CSLC_DRIVER_SIZE_BYTES,
        "python_path": IN_SIF_PYTHON_PATH,
        "python_resolved_path": IN_SIF_PYTHON_RESOLVED_PATH,
        "python_sha256": IN_SIF_PYTHON_SHA256,
        "python_size_bytes": IN_SIF_PYTHON_SIZE_BYTES,
    }
    for name, expected_value in exact_in_sif.items():
        observed = in_sif[name]
        if name.endswith("size_bytes"):
            _integer(observed, f"external_tcb.in_sif.{name}")
        elif name.endswith("sha256"):
            _hex(observed, f"external_tcb.in_sif.{name}")
        else:
            _absolute_posix_path(observed, f"external_tcb.in_sif.{name}")
        if observed != expected_value:
            _reject("E450", f"external_tcb.in_sif.{name} differs")

    driver_hash_stdout = f"{CSLC_DRIVER_SHA256}  {CSLC_DRIVER_INTERNAL_PATH}\n".encode(
        "ascii"
    )
    python_hash_stdout = f"{IN_SIF_PYTHON_SHA256}  {IN_SIF_PYTHON_PATH}\n".encode(
        "ascii"
    )
    driver_hash_argv = (
        "apptainer",
        "exec",
        "--cleanenv",
        SDK_SIF_PATH,
        "/usr/bin/sha256sum",
        CSLC_DRIVER_INTERNAL_PATH,
    )
    driver_stat_argv = (
        "apptainer",
        "exec",
        "--cleanenv",
        SDK_SIF_PATH,
        "/usr/bin/stat",
        "-Lc",
        "%s %a",
        CSLC_DRIVER_INTERNAL_PATH,
    )
    python_hash_argv = (
        "apptainer",
        "exec",
        "--cleanenv",
        SDK_SIF_PATH,
        "/usr/bin/sha256sum",
        IN_SIF_PYTHON_PATH,
    )
    python_stat_argv = (
        "apptainer",
        "exec",
        "--cleanenv",
        SDK_SIF_PATH,
        "/usr/bin/stat",
        "-Lc",
        "%s %a",
        IN_SIF_PYTHON_PATH,
    )
    python_resolve_argv = (
        "apptainer",
        "exec",
        "--cleanenv",
        SDK_SIF_PATH,
        "/usr/bin/readlink",
        "-f",
        IN_SIF_PYTHON_PATH,
    )
    identity_program = (
        "import platform;"
        "print(platform.python_implementation(),platform.python_version())"
    )
    python_version_argv = (
        "apptainer",
        "exec",
        "--cleanenv",
        SDK_SIF_PATH,
        IN_SIF_PYTHON_PATH,
        "-c",
        identity_program,
    )
    driver_hash_process = validate_process(
        in_sif["driver_hash_process"],
        "external_tcb.in_sif.driver_hash_process",
        expected_argv=driver_hash_argv,
        expected_executable=APPTAINER_PATH,
        expected_stdout=driver_hash_stdout,
    )
    driver_stat_process = validate_process(
        in_sif["driver_stat_process"],
        "external_tcb.in_sif.driver_stat_process",
        expected_argv=driver_stat_argv,
        expected_executable=APPTAINER_PATH,
        expected_stdout=(f"{CSLC_DRIVER_SIZE_BYTES} {CSLC_DRIVER_MODE_OCTAL}\n").encode(
            "ascii"
        ),
    )
    python_hash_process = validate_process(
        in_sif["python_hash_process"],
        "external_tcb.in_sif.python_hash_process",
        expected_argv=python_hash_argv,
        expected_executable=APPTAINER_PATH,
        expected_stdout=python_hash_stdout,
    )
    python_stat_process = validate_process(
        in_sif["python_stat_process"],
        "external_tcb.in_sif.python_stat_process",
        expected_argv=python_stat_argv,
        expected_executable=APPTAINER_PATH,
        expected_stdout=(
            f"{IN_SIF_PYTHON_SIZE_BYTES} {IN_SIF_PYTHON_MODE_OCTAL}\n"
        ).encode("ascii"),
    )
    python_resolve_process = validate_process(
        in_sif["python_resolve_process"],
        "external_tcb.in_sif.python_resolve_process",
        expected_argv=python_resolve_argv,
        expected_executable=APPTAINER_PATH,
        expected_stdout=f"{IN_SIF_PYTHON_RESOLVED_PATH}\n".encode("ascii"),
    )
    python_version_process = validate_process(
        in_sif["python_version_process"],
        "external_tcb.in_sif.python_version_process",
        expected_argv=python_version_argv,
        expected_executable=APPTAINER_PATH,
        expected_stdout=EXPECTED_IN_SIF_PYTHON_STDOUT,
    )
    return {
        "apptainer-buildcfg": apptainer_buildcfg_process,
        "apptainer-version": apptainer_version_process,
        "cslc-driver-hash": driver_hash_process,
        "cslc-driver-stat": driver_stat_process,
        "cslc-driver-version": version_probe_process,
        "in-sif-python-hash": python_hash_process,
        "in-sif-python-identity": python_version_process,
        "in-sif-python-resolve": python_resolve_process,
        "in-sif-python-stat": python_stat_process,
    }


def validate_receipt(value: dict[str, object]) -> bool:
    """Validate a parsed receipt and return whether it advances to D0."""

    receipt = _exact_keys(value, _RECEIPT_KEYS, "receipt")
    if receipt["schema"] != RECEIPT_SCHEMA:
        _reject("E300", "receipt.schema differs")
    if type(receipt["version"]) is not int or receipt["version"] != RECEIPT_VERSION:
        _reject("E300", "receipt.version differs")
    started, ended, campaign_root, environment_sha256 = _validate_attempt(receipt)
    contract = receipt["contract"]
    if contract is not None:
        _validate_contract(contract)
    probes = _object(receipt["probes"], "probes")
    prefix_sets = {
        frozenset(PROBE_ORDER[:count]) for count in range(len(PROBE_ORDER) + 1)
    }
    if frozenset(probes) not in prefix_sets:
        _reject("E306", "probe journal is not an execution prefix")
    for probe_id, process in probes.items():
        _retained_process(
            process,
            f"probes.{probe_id}",
            campaign_root=campaign_root,
            environment_sha256=environment_sha256,
            earliest=started,
            latest=ended,
        )
    advancing = _validate_outcome_and_authorization(receipt)
    if not advancing:
        return False
    for name in (
        "contract",
        "dependencies",
        "exclusivity",
        "external_tcb",
        "host",
        "network",
        "source",
    ):
        if receipt[name] is None:
            _reject("E304", f"passing receipt omits {name}")
    _source, repository_root = _validate_source(receipt["source"])
    frozen_contract = _validate_contract(receipt["contract"], repository_root)
    contract_record = receipt["source"]["g1l_contract_manifest_record"]
    if (
        contract_record["sha256"] != frozen_contract["sha256"]
        or contract_record["size_bytes"] != frozen_contract["size_bytes"]
    ):
        _reject("E310", "source manifest does not bind the G1-L contract")
    _validate_host(receipt["host"])
    _validate_exclusivity(
        receipt["exclusivity"],
        campaign_root=campaign_root,
        earliest=started,
        latest=ended,
    )
    _validate_network(receipt["network"])
    _validate_dependencies(receipt["dependencies"])
    expected_probes = _validate_external_tcb(
        receipt["external_tcb"],
        repository_root,
        campaign_root=campaign_root,
        environment_sha256=environment_sha256,
        earliest=started,
        latest=ended,
    )
    if probes != expected_probes:
        _reject("E460", "probe journal differs from external_tcb processes")
    return True


def load_receipt_bytes(payload: bytes) -> tuple[dict[str, object], bool]:
    """Strict-parse and validate one canonical receipt byte string."""

    if type(payload) is not bytes:
        _reject("E100", "receipt payload is not exactly bytes")
    if not payload or len(payload) > MAX_RECEIPT_BYTES:
        _reject("E100", "receipt violates the byte limit")
    if not payload.endswith(b"\n") or payload.endswith(b"\n\n"):
        _reject("E101", "receipt must end in exactly one LF")
    try:
        text = payload[:-1].decode("ascii")
    except UnicodeDecodeError as error:
        raise ReceiptVerificationError("E102", "receipt is not ASCII JSON") from error
    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except ReceiptVerificationError:
        raise
    except (json.JSONDecodeError, RecursionError) as error:
        raise ReceiptVerificationError("E102", "receipt is not strict JSON") from error
    if type(parsed) is not dict:
        _reject("E102", "receipt root is not an object")
    _check_json_budget(parsed)
    if canonical_json_bytes(parsed) + b"\n" != payload:
        _reject("E107", "receipt is not canonical ASCII JSON plus one LF")
    advancing = validate_receipt(parsed)
    return parsed, advancing


def verify_receipt_bytes(payload: bytes) -> dict[str, object]:
    """Return an independent advancing/non-advancing verification result."""

    receipt, advancing = load_receipt_bytes(payload)
    return _verification_result(receipt, advancing, payload)


def _verification_result(
    receipt: dict[str, object],
    advancing: bool,
    payload: bytes,
) -> dict[str, object]:
    outcome = _object(receipt["outcome"], "outcome")
    return {
        "advances_to_d0": advancing,
        "authorization": dict(AUTHORIZATION_FALSE),
        "g1l_qualified": advancing,
        "receipt_sha256": hashlib.sha256(payload).hexdigest(),
        "receipt_status": outcome["status"],
        "schema": RESULT_SCHEMA,
        "status": "verified-qualified" if advancing else "verified-retained-failure",
        "version": 1,
    }


def _live_fingerprint(info: os.stat_result) -> tuple[int, ...]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_mode,
        info.st_nlink,
        info.st_uid,
        info.st_gid,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _observe_live_path(
    path: Path,
    *,
    maximum: int,
    follow_final_symlink: bool = False,
    retain_payload: bool = False,
) -> tuple[dict[str, object], bytes | None]:
    """Stably stream-hash one live regular file without trusting its pathname."""

    if maximum <= 0:
        _reject("E510", "live file bound is invalid")
    try:
        declared = path.lstat()
        declared_is_link = stat.S_ISLNK(declared.st_mode)
        if declared_is_link and not follow_final_symlink:
            _reject("E510", f"live TCB path is a symlink: {path}")
        resolved = path.resolve(strict=True)
        before = resolved.lstat()
        if not stat.S_ISREG(before.st_mode):
            _reject("E510", f"live path is not a regular file: {path}")
        if before.st_size < 0 or before.st_size > maximum:
            _reject("E510", f"live file exceeds its byte bound: {path}")
        fingerprint = _live_fingerprint(before)
        declared_fingerprint = _live_fingerprint(declared) if declared_is_link else None
        flags = (
            os.O_RDONLY
            | getattr(os, "O_BINARY", 0)
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )
        descriptor = os.open(resolved, flags)
        chunks: list[bytes] = []
        try:
            opened = os.fstat(descriptor)
            if _live_fingerprint(opened) != fingerprint:
                _reject("E510", f"live file changed before hashing: {path}")
            digest = hashlib.sha256()
            total = 0
            while total < opened.st_size:
                chunk = os.read(
                    descriptor,
                    min(1 << 20, opened.st_size - total),
                )
                if not chunk:
                    _reject("E510", f"live file ended early: {path}")
                digest.update(chunk)
                total += len(chunk)
                if retain_payload:
                    chunks.append(chunk)
            if os.read(descriptor, 1):
                _reject("E510", f"live file grew while hashing: {path}")
            after_open = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        after_path = resolved.lstat()
        if (
            _live_fingerprint(after_open) != fingerprint
            or _live_fingerprint(after_path) != fingerprint
        ):
            _reject("E510", f"live file changed while hashing: {path}")
        if declared_is_link:
            after_declared = path.lstat()
            if (
                _live_fingerprint(after_declared) != declared_fingerprint
                or path.resolve(strict=True) != resolved
            ):
                _reject("E510", f"live symlink changed while hashing: {path}")
    except ReceiptVerificationError:
        raise
    except OSError as error:
        raise ReceiptVerificationError(
            "E510", f"live file cannot be observed: {path}"
        ) from error
    observed: dict[str, object] = {
        "ctime_ns": int(before.st_ctime_ns),
        "device": int(before.st_dev),
        "gid": int(before.st_gid),
        "inode": int(before.st_ino),
        "mode_octal": f"{stat.S_IMODE(before.st_mode):04o}",
        "mtime_ns": int(before.st_mtime_ns),
        "nlink": int(before.st_nlink),
        "path": str(path),
        "resolved_path": str(resolved),
        "sha256": digest.hexdigest(),
        "size_bytes": int(before.st_size),
        "stable": True,
        "uid": int(before.st_uid),
    }
    return observed, b"".join(chunks) if retain_payload else None


def _reobserve_identity(
    raw: object,
    context: str,
    *,
    follow_final_symlink: bool = False,
) -> None:
    expected = _object(raw, context)
    path = Path(_absolute_posix_path(expected["path"], f"{context}.path"))
    observed, _payload = _observe_live_path(
        path,
        maximum=MAX_TCB_FILE_BYTES,
        follow_final_symlink=follow_final_symlink,
    )
    if observed != expected:
        _reject("E511", f"{context} changed since collection")


def _manifest_safe_path(raw: object, context: str) -> str:
    value = _text(raw, context, nonempty=True)
    path = PurePosixPath(value)
    if (
        chr(92) in value
        or path.is_absolute()
        or str(path) != value
        or not path.parts
        or path.parts[0] == ".git"
        or any(part in {"", ".", ".."} for part in path.parts)
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        _reject("E520", f"{context} is not a safe manifest path")
    return value


def _parse_live_source_manifest(
    payload: bytes,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    if not payload or len(payload) > MAX_SOURCE_MANIFEST_BYTES:
        _reject("E520", "source manifest violates the byte limit")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise ReceiptVerificationError(
            "E520", "source manifest is not ASCII"
        ) from error
    if "\r" in text or not text.endswith("\n") or text.endswith("\n\n"):
        _reject("E520", "source manifest line endings differ")
    lines = text[:-1].split("\n")
    if len(lines) < 2:
        _reject("E520", "source manifest has no file records")
    values: list[object] = []
    for line in lines:
        try:
            value = json.loads(
                line,
                object_pairs_hook=_strict_object,
                parse_int=_bounded_integer,
                parse_float=_reject_float,
                parse_constant=_reject_constant,
            )
        except ReceiptVerificationError:
            raise
        except (json.JSONDecodeError, RecursionError) as error:
            raise ReceiptVerificationError(
                "E520", "source manifest JSON is invalid"
            ) from error
        if canonical_json_bytes(value).decode("ascii") != line:
            _reject("E520", "source manifest JSON is noncanonical")
        values.append(value)
    header = _exact_keys(
        values[0],
        {
            "control_paths_excluded_from_records",
            "entry_count",
            "hash_algorithm",
            "inventory_scope",
            "mode_scope",
            "records_digest_scope",
            "records_sha256",
            "schema",
            "version",
        },
        "source_manifest.header",
    )
    records = [
        _exact_keys(
            raw,
            {"mode", "path", "sha256", "size_bytes"},
            f"source_manifest.records[{index}]",
        )
        for index, raw in enumerate(values[1:])
    ]
    if (
        header["schema"] != SOURCE_MANIFEST_SCHEMA
        or header["version"] != SOURCE_MANIFEST_VERSION
        or header["hash_algorithm"] != "sha256"
        or header["inventory_scope"] != SOURCE_MANIFEST_INVENTORY_SCOPE
        or header["mode_scope"] != SOURCE_MANIFEST_MODE_SCOPE
        or header["records_digest_scope"] != SOURCE_MANIFEST_RECORDS_SCOPE
        or header["entry_count"] != len(records)
        or not records
        or header["control_paths_excluded_from_records"]
        != [
            SOURCE_GATE_CONTRACT_REPOSITORY_PATH,
            SOURCE_MANIFEST_REPOSITORY_PATH,
        ]
    ):
        _reject("E520", "source manifest header differs")
    records_digest = _hex(
        header["records_sha256"],
        "source_manifest.header.records_sha256",
    )
    previous: str | None = None
    casefolded: set[str] = set()
    for index, record in enumerate(records):
        context = f"source_manifest.records[{index}]"
        path = _manifest_safe_path(record["path"], f"{context}.path")
        if path in header["control_paths_excluded_from_records"]:
            _reject("E520", "source manifest records an excluded control path")
        if previous is not None and path <= previous:
            _reject("E520", "source manifest paths are not strictly sorted")
        if path.casefold() in casefolded:
            _reject("E520", "source manifest has a case-fold collision")
        casefolded.add(path.casefold())
        previous = path
        if record["mode"] not in {"100644", "100755"}:
            _reject("E520", f"{context}.mode differs")
        _integer(record["size_bytes"], f"{context}.size_bytes")
        if record["size_bytes"] > MAX_SOURCE_FILE_BYTES:
            _reject("E520", f"{context} exceeds the source-file bound")
        _hex(record["sha256"], f"{context}.sha256")
    record_rows = [canonical_json_bytes(record) + b"\n" for record in records]
    if hashlib.sha256(b"".join(record_rows)).hexdigest() != records_digest:
        _reject("E520", "source manifest records digest differs")
    return header, records


def _workspace_manifest_records(
    root: Path,
    exclusions: set[str],
) -> list[dict[str, object]]:
    relative_paths: list[str] = []
    folded: set[str] = set()

    def visit(directory: Path, prefix: PurePosixPath | None = None) -> None:
        try:
            with os.scandir(directory) as iterator:
                entries = sorted(iterator, key=lambda entry: entry.name)
        except OSError as error:
            raise ReceiptVerificationError(
                "E521", "source workspace cannot be scanned"
            ) from error
        for entry in entries:
            if prefix is None and entry.name == ".git":
                continue
            relative_path = (
                PurePosixPath(entry.name) if prefix is None else prefix / entry.name
            )
            relative = _manifest_safe_path(
                relative_path.as_posix(),
                "source workspace path",
            )
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError as error:
                raise ReceiptVerificationError(
                    "E521", "source workspace entry cannot be stated"
                ) from error
            if stat.S_ISLNK(info.st_mode):
                _reject("E521", "source workspace contains a symlink")
            if stat.S_ISDIR(info.st_mode):
                visit(Path(entry.path), relative_path)
            elif stat.S_ISREG(info.st_mode):
                if relative in exclusions:
                    continue
                if relative.casefold() in folded:
                    _reject("E521", "source workspace has a case-fold collision")
                folded.add(relative.casefold())
                relative_paths.append(relative)
            else:
                _reject("E521", "source workspace contains a special file")

    visit(root)
    records: list[dict[str, object]] = []
    for relative in sorted(relative_paths):
        path = root / Path(*PurePosixPath(relative).parts)
        observed, _payload = _observe_live_path(
            path,
            maximum=MAX_SOURCE_FILE_BYTES,
        )
        mode = int(str(observed["mode_octal"]), 8)
        records.append(
            {
                "mode": "100755" if mode & 0o111 else "100644",
                "path": relative,
                "sha256": observed["sha256"],
                "size_bytes": observed["size_bytes"],
            }
        )
    return records


def _run_live_git(
    repository_root: Path,
    *arguments: str,
    allowed_statuses: tuple[int, ...] = (0,),
) -> str:
    try:
        completed = subprocess.run(
            ("/usr/bin/git", *arguments),
            cwd=repository_root,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            check=False,
            timeout=15,
            env={
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
                "TZ": "UTC",
            },
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ReceiptVerificationError("E522", "live Git observation failed") from error
    if (
        completed.returncode not in allowed_statuses
        or completed.stderr
        or len(completed.stdout) > 2 * 1024 * 1024
    ):
        _reject("E522", f"live Git observation failed: {' '.join(arguments)}")
    try:
        return completed.stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise ReceiptVerificationError(
            "E522", "live Git output is not UTF-8"
        ) from error


def _live_git_is_ancestor(
    repository_root: Path,
    ancestor: str,
    descendant: str,
) -> bool:
    try:
        completed = subprocess.run(
            (
                "/usr/bin/git",
                "merge-base",
                "--is-ancestor",
                ancestor,
                descendant,
            ),
            cwd=repository_root,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            check=False,
            timeout=15,
            env={
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
                "TZ": "UTC",
            },
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ReceiptVerificationError(
            "E522", "live Git ancestry observation failed"
        ) from error
    if completed.returncode not in {0, 1} or completed.stdout or completed.stderr:
        _reject("E522", "live Git ancestry observation is invalid")
    return completed.returncode == 0


def _parse_live_tag_message(payload: str) -> dict[str, str]:
    lines = payload.splitlines()
    if not lines or lines[0] != ("WaferQEq Experiment016 G1-S source qualification v4"):
        _reject("E523", "source tag message header differs")
    fields: dict[str, str] = {}
    for line in lines[1:]:
        if not line:
            continue
        if ": " not in line:
            _reject("E523", "source tag message line grammar differs")
        name, value = line.split(": ", 1)
        if (
            re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) is None
            or not value
            or any(ord(character) < 32 or ord(character) == 127 for character in value)
            or name in fields
        ):
            _reject("E523", "source tag message field grammar differs")
        fields[name] = value
    return fields


def _verify_live_source(receipt: dict[str, object]) -> None:
    source = _object(receipt["source"], "source")
    repository_root = Path(str(source["repository_root"]))
    try:
        root_info = repository_root.lstat()
        if stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode):
            _reject("E520", "live source root is not a real directory")
        if repository_root.resolve(strict=True) != repository_root:
            _reject("E520", "live source root resolution differs")
    except ReceiptVerificationError:
        raise
    except OSError as error:
        raise ReceiptVerificationError(
            "E520", "live source root is unavailable"
        ) from error
    head = _run_live_git(repository_root, "rev-parse", "--verify", "HEAD").strip()
    if head != source["head"]:
        _reject("E522", "live source HEAD differs")
    if _run_live_git(
        repository_root,
        "status",
        "--porcelain=v1",
        "--untracked-files=all",
    ):
        _reject("E522", "live source workspace is dirty")
    tags = sorted(
        line
        for line in _run_live_git(
            repository_root,
            "tag",
            "--points-at",
            "HEAD",
        ).splitlines()
        if line
    )
    if tags != [EXPECTED_SOURCE_TAG] or tags != source["exact_tags"]:
        _reject("E522", "live source exact-tag set differs")
    tag_ref = f"refs/tags/{EXPECTED_SOURCE_TAG}"
    if (
        _run_live_git(
            repository_root,
            "cat-file",
            "-t",
            tag_ref,
        ).strip()
        != "tag"
    ):
        _reject("E522", "live source tag is not annotated")
    if (
        _run_live_git(
            repository_root,
            "rev-parse",
            f"{EXPECTED_SOURCE_TAG}^{{commit}}",
        ).strip()
        != head
    ):
        _reject("E522", "live source tag target differs")
    if (
        _run_live_git(
            repository_root,
            "rev-parse",
            tag_ref,
        ).strip()
        != source["source_tag_object"]
    ):
        _reject("E522", "live source tag object differs")
    if (
        _run_live_git(
            repository_root,
            "rev-parse",
            "HEAD^{tree}",
        ).strip()
        != source["tree"]
    ):
        _reject("E522", "live source tree differs")
    if not _live_git_is_ancestor(
        repository_root, G0_PARENT_COMMIT, head
    ) or not _live_git_is_ancestor(
        repository_root,
        PARENT_G1_SOURCE_COMMIT,
        head,
    ):
        _reject("E522", "live source ancestry differs")
    parent_tag_ref = f"refs/tags/{PARENT_G1_SOURCE_TAG}"
    if (
        _run_live_git(
            repository_root,
            "cat-file",
            "-t",
            parent_tag_ref,
        ).strip()
        != "tag"
        or _run_live_git(
            repository_root,
            "rev-parse",
            parent_tag_ref,
        ).strip()
        != PARENT_G1_SOURCE_TAG_OBJECT
        or _run_live_git(
            repository_root,
            "rev-parse",
            f"{PARENT_G1_SOURCE_TAG}^{{commit}}",
        ).strip()
        != PARENT_G1_SOURCE_COMMIT
    ):
        _reject("E522", "live parent G1-S tag custody differs")
    if (
        _run_live_git(
            repository_root,
            "remote",
            "get-url",
            "origin",
        ).strip()
        != EXPECTED_ORIGIN
    ):
        _reject("E522", "live source origin differs")

    manifest_path = repository_root / SOURCE_MANIFEST_REPOSITORY_PATH
    manifest_observed, manifest_payload = _observe_live_path(
        manifest_path,
        maximum=MAX_SOURCE_MANIFEST_BYTES,
        retain_payload=True,
    )
    if manifest_payload is None:
        _reject("E520", "live source manifest was not retained")
    if (
        manifest_observed["sha256"] != source["source_manifest_sha256"]
        or manifest_observed["size_bytes"] != source["source_manifest_size_bytes"]
    ):
        _reject("E520", "live source manifest identity differs")
    header, records = _parse_live_source_manifest(manifest_payload)
    workspace_records = _workspace_manifest_records(
        repository_root,
        {
            SOURCE_GATE_CONTRACT_REPOSITORY_PATH,
            SOURCE_MANIFEST_REPOSITORY_PATH,
        },
    )
    if records != workspace_records:
        _reject("E521", "live workspace differs from source manifest")
    if (
        header["entry_count"] != source["source_manifest_entry_count"]
        or header["records_sha256"] != source["source_manifest_records_sha256"]
    ):
        _reject("E520", "live source manifest receipt binding differs")
    matching_contract_records = [
        record
        for record in records
        if record["path"] == FROZEN_CONTRACT_REPOSITORY_PATH
    ]
    if (
        len(matching_contract_records) != 1
        or matching_contract_records[0] != source["g1l_contract_manifest_record"]
    ):
        _reject("E520", "live manifest G1-L contract record differs")

    source_contract_path = repository_root / SOURCE_GATE_CONTRACT_REPOSITORY_PATH
    source_contract_observed, _payload = _observe_live_path(
        source_contract_path,
        maximum=2 * 1024 * 1024,
    )
    if source_contract_observed["sha256"] != source["source_gate_contract_sha256"]:
        _reject("E520", "live G1-S contract identity differs")
    contract = _object(receipt["contract"], "contract")
    g1l_contract_path = repository_root / FROZEN_CONTRACT_REPOSITORY_PATH
    contract_observed, _payload = _observe_live_path(
        g1l_contract_path,
        maximum=2 * 1024 * 1024,
    )
    if (
        contract_observed["resolved_path"] != contract["resolved_path"]
        or contract_observed["mode_octal"] != contract["mode_octal"]
        or contract_observed["sha256"] != contract["sha256"]
        or contract_observed["size_bytes"] != contract["size_bytes"]
    ):
        _reject("E511", "live frozen G1-L contract identity differs")

    tag_message = _run_live_git(
        repository_root,
        "for-each-ref",
        "--format=%(contents)",
        tag_ref,
    )
    tag_fields = _parse_live_tag_message(tag_message)
    required_fields = {
        "contract-sha256": str(source["source_gate_contract_sha256"]),
        "source-gate-receipt-sha256": str(source["source_gate_receipt_sha256"]),
        "source-gate-status": "qualified",
        "source-manifest-sha256": str(source["source_manifest_sha256"]),
    }
    for name, expected in required_fields.items():
        if tag_fields.get(name) != expected:
            _reject("E523", f"source tag field {name!r} differs")


def _verify_live_tcb(receipt: dict[str, object]) -> None:
    tcb = _object(receipt["external_tcb"], "external_tcb")
    sdk_directory = _object(tcb["sdk_directory"], "external_tcb.sdk_directory")
    sdk_path = Path(str(sdk_directory["path"]))
    try:
        info = sdk_path.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            _reject("E511", "live SDK directory is not a real directory")
        candidates = sorted(
            entry.name for entry in sdk_path.iterdir() if entry.name.endswith(".sif")
        )
    except ReceiptVerificationError:
        raise
    except OSError as error:
        raise ReceiptVerificationError(
            "E511", "live SDK directory cannot be enumerated"
        ) from error
    if candidates != [SDK_SIF_NAME] or candidates != sdk_directory["sif_candidates"]:
        _reject("E511", "live SDK SIF candidate set differs")
    for name in (
        "sdk_sif",
        "cslc",
        "cs_python",
        "sdk_debug_shell",
        "version_probe",
        "version_probe_interpreter",
    ):
        _reobserve_identity(tcb[name], f"external_tcb.{name}")
    apptainer = _object(tcb["apptainer"], "external_tcb.apptainer")
    _reobserve_identity(
        apptainer["executable"],
        "external_tcb.apptainer.executable",
    )
    for name, root, follow in (
        ("config_files", Path("/etc/apptainer"), False),
        ("helper_files", Path("/usr/libexec/apptainer"), False),
        ("dynamic_libraries", None, True),
    ):
        records = _array(
            apptainer[name],
            f"external_tcb.apptainer.{name}",
        )
        if root is not None:
            try:
                live_paths = sorted(
                    str(path) for path in root.rglob("*") if path.is_file()
                )
            except OSError as error:
                raise ReceiptVerificationError(
                    "E511", f"live {name} closure cannot be enumerated"
                ) from error
            if live_paths != [str(record["path"]) for record in records]:
                _reject("E511", f"live {name} closure path set differs")
        for index, record in enumerate(records):
            _reobserve_identity(
                record,
                f"external_tcb.apptainer.{name}[{index}]",
                follow_final_symlink=follow,
            )


def _verify_same_host_pass(
    receipt: dict[str, object],
    receipt_path: Path,
) -> None:
    if os.name != "posix" or not sys.platform.startswith("linux"):
        _reject("E500", "same-host verification is Linux-only")
    attempt = _object(receipt["attempt"], "attempt")
    campaign_root = Path(str(attempt["campaign_root"]))
    try:
        root_info = campaign_root.lstat()
        if (
            stat.S_ISLNK(root_info.st_mode)
            or not stat.S_ISDIR(root_info.st_mode)
            or stat.S_IMODE(root_info.st_mode) != 0o700
        ):
            _reject("E500", "live campaign root identity differs")
        if receipt_path.resolve(strict=True).parent != campaign_root:
            _reject("E500", "receipt is not in its original campaign root")
    except ReceiptVerificationError:
        raise
    except OSError as error:
        raise ReceiptVerificationError(
            "E500", "live campaign root cannot be observed"
        ) from error
    run_name = str(attempt["run_name"])
    claim_payload = f"waferqeq-exp016-g1l-attempt-v1 {run_name}\n".encode("ascii")
    claim_observed, observed_payload = _observe_live_path(
        campaign_root / "attempt.claim",
        maximum=1024,
        retain_payload=True,
    )
    claim = _object(attempt["one_shot_claim"], "attempt.one_shot_claim")
    if (
        observed_payload != claim_payload
        or claim_observed["mode_octal"] != claim["mode_octal"]
        or claim_observed["sha256"] != claim["sha256"]
        or claim_observed["size_bytes"] != claim["size_bytes"]
    ):
        _reject("E500", "live attempt claim differs")
    _verify_live_source(receipt)
    _verify_live_tcb(receipt)


def _read_receipt_file(path: Path) -> bytes:
    try:
        if path.is_symlink():
            _reject("E110", "receipt path is a symlink")
        flags = os.O_RDONLY
        if hasattr(os, "O_BINARY"):
            flags |= os.O_BINARY
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        descriptor = os.open(path, flags)
    except ReceiptVerificationError:
        raise
    except OSError as error:
        raise ReceiptVerificationError(
            "E110", "receipt file cannot be opened"
        ) from error
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            _reject("E110", "receipt file is not regular")
        if before.st_size <= 0 or before.st_size > MAX_RECEIPT_BYTES:
            _reject("E110", "receipt file violates the byte limit")
        chunks: list[bytes] = []
        remaining = MAX_RECEIPT_BYTES + 1
        while remaining:
            chunk = os.read(descriptor, min(remaining, 64 * 1024))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    payload = b"".join(chunks)
    stable_fields = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_uid,
        before.st_gid,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    )
    if stable_fields != (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_nlink,
        after.st_uid,
        after.st_gid,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
    ):
        _reject("E110", "receipt file changed while it was read")
    if len(payload) != before.st_size:
        _reject("E110", "receipt file read is incomplete")
    return payload


def verify_receipt_path(path: str | Path) -> dict[str, object]:
    """Verify one retained receipt from a regular nonsymlink local file."""

    return verify_receipt_bytes(_read_receipt_file(Path(path)))


def _verify_digest_sidecar(
    receipt_path: Path,
    digest_path: Path,
    payload: bytes,
) -> None:
    if receipt_path.name != RECEIPT_NAME or digest_path.name != RECEIPT_DIGEST_NAME:
        _reject("E111", "receipt or digest filename differs")
    try:
        if receipt_path.parent.resolve(strict=True) != digest_path.parent.resolve(
            strict=True
        ):
            _reject("E111", "receipt digest is not an exact sibling")
    except ReceiptVerificationError:
        raise
    except OSError as error:
        raise ReceiptVerificationError(
            "E111", "receipt artifact directory cannot be resolved"
        ) from error
    digest_payload = _read_receipt_file(digest_path)
    expected = f"{hashlib.sha256(payload).hexdigest()}  {RECEIPT_NAME}\n".encode(
        "ascii"
    )
    if digest_payload != expected:
        _reject("E111", "receipt digest sidecar bytes differ")


def verify_receipt_artifacts(
    receipt_path: str | Path,
    digest_path: str | Path,
    *,
    same_host: bool = True,
) -> dict[str, object]:
    """Verify the exact receipt/sidecar pair and, for a pass, live host state."""

    receipt_file = Path(receipt_path)
    digest_file = Path(digest_path)
    payload = _read_receipt_file(receipt_file)
    _verify_digest_sidecar(receipt_file, digest_file, payload)
    receipt, advancing = load_receipt_bytes(payload)
    if advancing and same_host:
        _verify_same_host_pass(receipt, receipt_file)
    return _verification_result(receipt, advancing, payload)


verify_receipt_file = verify_receipt_path
G1LReceiptVerificationError = ReceiptVerificationError


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise ReceiptVerificationError("E001", "invalid command-line arguments")


def main(argv: list[str] | None = None) -> int:
    parser = _ArgumentParser(add_help=True)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--receipt-sha256", required=True, type=Path)
    try:
        arguments = parser.parse_args(argv)
        result = verify_receipt_artifacts(
            arguments.receipt,
            arguments.receipt_sha256,
        )
    except ReceiptVerificationError as error:
        message = " ".join(str(error).split())[:192]
        print(
            f"G1-L receipt rejected [{error.code}]: {message}",
            file=sys.stderr,
        )
        return 2
    except (OSError, TypeError, ValueError):
        print(
            "G1-L receipt rejected [E999]: internal verification failure",
            file=sys.stderr,
        )
        return 2
    print(canonical_json_bytes(result).decode("ascii"))
    return 0 if result["advances_to_d0"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
