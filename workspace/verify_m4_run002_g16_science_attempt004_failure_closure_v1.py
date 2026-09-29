"""Offline verifier for the sealed attempt-004 Run002 failure closure.

This program performs no network access and writes no files.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tarfile


ROOT = Path(__file__).resolve().parent
CLOSURE = ROOT / "m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json"
EXPECTED_CLOSURE_SHA256 = "1b3db93cce02fc167ee6346a5b14c4d3bbc483320e41971fcc3f52057dc0c281"

FILES = {
    "stdout": ("m4-run002-g16-science-attempt004-stdout-v2.bin", 178108, "4a84e2b2c17837a905018c490591c3dad88d91dba7b650cc28a65408ab0c5d6d"),
    "stderr": ("m4-run002-g16-science-attempt004-stderr-v2.bin", 0, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    "capture": ("m4-run002-g16-science-attempt004-launch-capture-v2.json", 12080, "7ae3e6bc460b257514fce9451f6d9eb351b5a7e85e6fb053dee5a407021866e7"),
    "evidence": ("m4-run002-g16-science-attempt004-evidence-v2.tar.gz", 56867, "597ef73b2622f21046141893bc6205234373987ced3d8049894a06b37f9b7346"),
    "authorization": ("m4_run002_g16_science_attempt004_manual_retry_authorization_v2.json", 10554, "cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db"),
    "launcher": ("m4-run002-g16-science-attempt004-launch-once-v2.py", 53919, "60a5cbc184d80ae4da0da00066fd5f19c1588a7eb3dc8e21a606ed267edfcf11"),
    "driver_template": ("m4-run002-g16-science-attempt004-driver-v2.template.sh", 70741, "668196c9da0ed29e41c3e650cb62fb275f558e7ea2cfa8f6ce784bd6fa9f3bef"),
    "driver": ("m4-run002-g16-science-attempt004-driver-v2.materialized.sh", 50153109, "6b8d74d977329fb4b0282f2f9b63823ce806f2cc87afb454a2487cdfa71e7a28"),
    "bundle": ("wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle", 3715914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57"),
    "wrapper": ("wafer-qeq-m4/experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh", 121648, "768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283"),
    "compile_auditor": ("wafer-qeq-m4/experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py", 32289, "a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6"),
    "elf_parser": ("wafer-qeq-m4/experiments/016_generic_csl_backend/compiler_facts_v2.py", 70113, "c8af884a1f98ea6948228a7b137f789ae8a1e14eb33e253400f9a5967c1fade0"),
    "gate_e": ("wafer-qeq-m4/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz", 30082067, "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"),
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def exact_file(name: str) -> tuple[Path, bytes]:
    relative, expected_size, expected_hash = FILES[name]
    path = ROOT / relative
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not path.is_symlink(), f"{name} is not a regular non-symlink")
    require(info.st_nlink == 1, f"{name} link count differs")
    payload = path.read_bytes()
    require(len(payload) == expected_size and sha256(payload) == expected_hash, f"{name} identity differs")
    require(path.read_bytes() == payload, f"{name} changed during stable read")
    if name in {"stdout", "stderr", "capture", "evidence", "authorization", "launcher", "driver_template", "driver", "gate_e"}:
        attributes = getattr(info, "st_file_attributes", 0)
        require(bool(attributes & stat.FILE_ATTRIBUTE_READONLY), f"{name} is not read-only")
    return path, payload


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


closure_info = CLOSURE.lstat()
require(stat.S_ISREG(closure_info.st_mode) and not CLOSURE.is_symlink(), "closure is not regular")
require(closure_info.st_nlink == 1, "closure link count differs")
require(bool(getattr(closure_info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_READONLY), "closure is not read-only")
closure_bytes = CLOSURE.read_bytes()
require(sha256(closure_bytes) == EXPECTED_CLOSURE_SHA256, "closure identity differs")
require(CLOSURE.read_bytes() == closure_bytes, "closure changed during stable read")
closure = json.loads(closure_bytes)
require(closure["status"] == "closed-postclaim-postcompile-compiled-tree-audit-symbol-selector-failure-no-scientific-result", "closure status differs")
require(closure["attempt"]["connection_processes_started"] == 1, "connection ledger differs")
require(closure["attempt"]["wrapper_invocations"] == 1, "wrapper invocation ledger differs")
require(closure["attempt"]["ssh_exit_code"] == closure["attempt"]["wrapper_exit_code"] == 2, "exit ledger differs")
require(closure["attempt"]["transport_postvalidation_status"] == 0, "transport status differs")
require(not closure["attempt"]["automatic_retry_performed"] and not closure["attempt"]["retry_performed_within_attempt"], "retry ledger differs")
require(closure["authority"]["one_shot_science_campaign_consumed"], "campaign is not marked consumed")
require(closure["authority"]["attempt004_transport_authority_consumed"], "transport authority is not marked consumed")
require(closure["authority"]["connection_allowance_consumed"] == "1/1", "connection allowance differs")
require(closure["authority"]["wrapper_allowance_consumed"] == "1/1", "wrapper allowance differs")
require(closure["authority"]["machine_global_run002_claim_consumed"], "claim is not marked consumed")
require(not closure["authority"]["automatic_retry_authorized"] and not closure["authority"]["retry_within_attempt_authorized"] and not closure["authority"]["subsequent_manual_retry_authorized"], "closure authorizes a retry")
require(not closure["authority"]["cleanup_authorized"] and closure["authority"]["no_cleanup_performed"], "cleanup authority/ledger differs")
require(not closure["execution_boundary"]["scientific_result_exists"], "closure claims a scientific result")

loaded = {name: exact_file(name) for name in FILES}
stdout = loaded["stdout"][1]
stderr = loaded["stderr"][1]
capture = json.loads(loaded["capture"][1])
evidence = loaded["evidence"][1]
require(stderr == b"", "stderr is not empty")
require(capture["connection_processes_started"] == 1 and capture["exit_code"] == 2, "capture process facts differ")
require(capture["attempt004_transport_authority_consumed"] is True, "capture authority fact differs")
require(capture["stdin"]["submitted_via_communicate"] is True and capture["stdin"]["remote_full_consumption_proven"] is True, "stdin custody differs")
require(capture["launcher_exception"] is None and capture["process_still_running_after_exception_wait"] is False, "launcher terminal state differs")
require(not capture["retry_performed"] and not capture["automatic_retry_performed"] and not capture["retry_performed_within_attempt"], "capture retry ledger differs")

launcher = load_module("attempt004_launcher_verifier", loaded["launcher"][0])
require(launcher.transport_completed(stdout), "terminal marker is not unique and final")
framed_evidence, wrapper_status, transport_status = launcher.extract_evidence(stdout)
require(framed_evidence == evidence, "framed evidence differs from sealed archive")
require(wrapper_status == 2 and transport_status == 0, "terminal frame statuses differ")
validation = launcher.validate_evidence(evidence, wrapper_status, transport_status)
require(validation["members"] == 42, "approved evidence validator member count differs")

with tarfile.open(fileobj=__import__("io").BytesIO(evidence), mode="r:gz") as archive:
    members = archive.getmembers()
    require(len(members) == 42, "archive member count differs")
    names = [member.name for member in members]
    require(len(names) == len(set(names)), "archive has duplicate paths")
    member_bytes: dict[str, bytes] = {}
    member_modes: dict[str, int] = {}
    for member in members:
        pure = PurePosixPath(member.name)
        require(not pure.is_absolute() and ".." not in pure.parts and pure.as_posix() == member.name, "unsafe archive path")
        require(member.isfile() and not member.issym() and not member.islnk(), "archive has a non-regular member")
        require(member.uid == 0 and member.gid == 0 and not member.pax_headers, "archive metadata differs")
        extracted = archive.extractfile(member)
        require(extracted is not None, "archive member cannot be read")
        member_bytes[member.name] = extracted.read()
        member_modes[member.name] = member.mode

manifest = json.loads(member_bytes["transport/evidence-members.json"])
records = manifest["members"]
require(len(records) == 41, "evidence manifest count differs")
require([record["path"] for record in records] == sorted(set(names) - {"transport/evidence-members.json"}), "evidence manifest paths differ")
for record in records:
    payload = member_bytes[record["path"]]
    require(record["bytes"] == len(payload) and record["sha256"] == sha256(payload), "manifest byte identity differs")
    require(int(record["mode"], 8) == member_modes[record["path"]], "manifest mode differs")

status = json.loads(member_bytes["transport/status.json"])
require(status["connections_this_attempt"] == 1 and status["one_connection"] is True, "remote connection ledger differs")
require(status["wrapper_exit_status"] == 2 and status["transport_postvalidation_status"] == 0, "remote status differs")
require(status["campaign_namespace_preserved_remote"] is True, "campaign namespace preservation differs")
require(status["preserved_qualification_state"]["unchanged"] is True, "prior-state preservation differs")
require(status["preserved_qualification_state"]["before_sha256"] == status["preserved_qualification_state"]["after_sha256"] == "b755b660f9e1e3d842594aadbfbd7f129d496fe9171f3b9dffa7879d249f08ea", "prior-state hash differs")
require(not status["retry_performed"] and not status["automatic_retry_performed"] and not status["retry_performed_within_attempt"], "remote retry ledger differs")

wrapper_ledger = member_bytes["transport/wrapper-status.txt"].decode("utf-8")
require("wrapper_exit_status=2\n" in wrapper_ledger and "wrapper_invocations=1\n" in wrapper_ledger, "wrapper ledger differs")
compile_log = member_bytes["campaign/logs/compile.log"].decode("utf-8", "strict")
require(compile_log.count("Compilation successful") == 1, "compilation-success ledger differs")
sdk_record = member_bytes["campaign/logs/sdk-artifact.sha256"].decode("utf-8", "strict")
require(sdk_record == "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a  /home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n", "SDK identity differs")
audit_log = member_bytes["campaign/logs/compile-audit.log"].decode("utf-8", "strict")
failure_line = "M4CompileAuditError: M4 PE rank 0 task 'reduce_mod.f_send_ctrl' is not at exact slot 17"
require(audit_log.count(failure_line) == 1, "compile-audit failure differs")
combined = member_bytes["transport/wrapper-combined.log"].decode("utf-8", "strict")
require(combined.count(failure_line) == 1 and combined.endswith("ERROR: Campaign step failed: compile-audit\n"), "wrapper terminal failure differs")

authority = {
    "transport/attempt001-failure-closure.json": "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284",
    "transport/attempt002-manual-retry-authorization.json": "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41",
    "transport/attempt002-failure-closure.json": "eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32",
    "transport/attempt003-manual-retry-authorization.json": "b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804",
    "transport/attempt003-failure-closure.json": "d16bc008f20e198c7d1f8e6d5bbe8e1764e95c1eb6044da6fd2e9a3d359a6e54",
    "transport/manual-retry-authorization.json": "cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db",
}
for name, digest in authority.items():
    require(sha256(member_bytes[name]) == digest, f"authority member differs: {name}")

inventory_lines = member_bytes["transport/campaign-inventory.jsonl"].decode("utf-8").splitlines()
require(len(inventory_lines) == 160, "campaign inventory count differs")
inventory = [json.loads(line) for line in inventory_lines]
rank0 = [entry for entry in inventory if entry["path"] == "compiled-v2/bin/out_0_0.elf"]
require(rank0 == [{"mode": "0o700", "nlink": 1, "path": "compiled-v2/bin/out_0_0.elf", "sha256": "29f0dc1ebbe85e5578ead629e0cf76948b27f2322b58290c05b5b4272548c722", "size_bytes": 54248, "type": "file"}], "rank0 inventory identity differs")
require(not any(entry["path"].endswith(("result.json", "verification.json")) for entry in inventory), "inventory contains a scientific result")
require(not any(entry["type"] == "file" and (entry["path"].startswith("materialization-") or entry["path"].startswith("qualification/") or entry["path"].startswith("retained/")) for entry in inventory), "inventory contains post-audit execution files")
require(not any(entry["path"].endswith(("m4-compiled-v2-audit.json", "capture.json")) for entry in inventory), "inventory contains a completed audit or runtime capture")

audit = load_module("attempt004_compile_audit_verifier", loaded["compile_auditor"][0])
require(audit.EXPECTED_TASKS[3:] == (("reduce_mod.f_send_ctrl", 17), ("reduce_mod.f_send_data", 18), ("reduce_mod.f_state_entry", 19), ("reduce_mod.f_lock", 20)), "historical failing selector changed")
elf = load_module("attempt004_elf_parser_verifier", loaded["elf_parser"][0])
gate_e_pattern = re.compile(r"m3-geometry-batching-campaign-v4/compiled/(r[1-6])/bin/out_(\d+)_0[.]elf")
corrected = audit.EXPECTED_TASKS[:3] + (("trampoline.reduce_mod.f_send_ctrl", 17), ("trampoline.reduce_mod.f_send_data", 18), ("trampoline.reduce_mod.f_state_entry", 19), ("trampoline.reduce_mod.f_lock", 20))
checked = 0
assertions = 0
old_r2_failures = 0
observed_gate_e_paths: set[tuple[str, int]] = set()
with tarfile.open(loaded["gate_e"][0], "r:gz") as archive:
    for member in archive.getmembers():
        match = gate_e_pattern.fullmatch(member.name)
        if match is None:
            continue
        geometry, rank = match.groups()
        observed_gate_e_paths.add((geometry, int(rank)))
        extracted = archive.extractfile(member)
        require(extracted is not None, "Gate-E ELF cannot be read")
        parsed = elf._parse_elf(extracted.read(), label=f"{geometry}-rank{rank}", expected_fabric_dimensions=None)
        symbols = elf._parse_symbols(parsed)
        table = parsed.sections_by_name[".task_table"]
        for symbol_name, task_id in corrected:
            matches = [symbol for symbol in symbols if symbol.name == symbol_name]
            require(len(matches) == 1, "corrected Gate-E task symbol is not unique")
            symbol = matches[0]
            require(symbol.binding == 0 and symbol.symbol_type == 2 and symbol.section_index == table.index and symbol.value == table.address + task_id * 16 and symbol.size_bytes == 16, "corrected Gate-E task assertion failed")
            assertions += 1
        if geometry == "r2":
            implementation = [symbol for symbol in symbols if symbol.name == "reduce_mod.f_send_ctrl"]
            require(len(implementation) == 1, "Gate-E implementation symbol is not unique")
            symbol = implementation[0]
            if not (symbol.binding == 0 and symbol.symbol_type == 2 and symbol.section_index == table.index and symbol.value == table.address + 17 * 16 and symbol.size_bytes == 16):
                old_r2_failures += 1
        checked += 1
require(checked == 630 and assertions == 4410, "Gate-E diagnostic coverage differs")
require(observed_gate_e_paths == {(f"r{geometry}", rank) for geometry in range(1, 7) for rank in range(105)}, "Gate-E geometry/rank coverage differs")
require(old_r2_failures == 105, "historical selector did not reproduce 105/105 failures")

print(
    "RUN002_SCIENCE_ATTEMPT004_FAILURE_CLOSURE_VERIFY_PASS "
    f"closure={len(closure_bytes)}:{sha256(closure_bytes)} "
    f"evidence={len(evidence)}:{sha256(evidence)} members=42 manifest=41 inventory=160 "
    "connections=1 wrapper_invocations=1 ssh_exit=2 wrapper_exit=2 transport=0 "
    "gate_e_program_elfs=630 corrected_assertions=4410 corrected_failures=0 old_r2_failures=105 "
    "scientific_result=false retry=false network=false"
)
