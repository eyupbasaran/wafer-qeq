"""Assemble or verify a bounded review packet; never execute scientific code."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PARENT = "ccf4fbf921d63cc22757f95ed806cc3f80383fca"
SCIENCE = "5272cc8678edba025f5a361977e10d5410e6d853"
OLD_MANIFEST = "reviews/2026-10-01-pro/PACKET_MANIFEST.json"
CODE = [
    "workspace/lattice_exact_filter_20261001_v1/candidate.py",
    "workspace/lattice_solver_integration_20261001_v1/campaign.py",
    "workspace/lattice_solver_integration_20261001_v1/engines.py",
    "workspace/lattice_solver_integration_20261001_v1/io_contract.py",
]
FOLLOWUP = {
    "PLAN_TR.md": "43aca4a469d6fbb24e036cd0db1a0727ba0f1a46dec4313b1e48626f1bd40582",
    "check_pro_arithmetic.py": "76a112ebb91d798a84c6735d518455b489a8114017f9a91b5ecf4984bd4d6c1a",
    "PRO_ARITHMETIC_CHECK.json": "5fedf26fdb2b813f0d0367c839cb59448c29d724e7f4c6e056718d543b294fd7",
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def source(path):
    target = (REPO / path).resolve()
    need(target.is_relative_to(REPO), "Source outside repository")
    raw = target.read_bytes()
    raw.decode("utf8")
    return raw


def committed(path, commit):
    return subprocess.run(
        ["git", "show", commit + ":" + path], cwd=REPO,
        capture_output=True, check=True, timeout=20,
    ).stdout


def assemble():
    old_raw = source(OLD_MANIFEST)
    need(old_raw == committed(OLD_MANIFEST, PARENT), "Prior manifest changed")
    old = json.loads(old_raw)
    need(old["scientific_snapshot"] == SCIENCE, "Wrong scientific snapshot")
    need(len(old["sources"]) == 22, "Unexpected prior selection")
    rows, parts = [], []
    prompt = (HERE / "PROMPT_TR.md").read_bytes()
    prompt.decode("utf8")
    parts.extend([
        b"QEq review packet for 2 October 2026 Istanbul\n",
        b"CURATED COMPLETE TEXT SOURCES; NOT ALL RAW NUMERICAL EVIDENCE.\n",
        b"No new solver run or research-window authorization in this handoff.\n\n",
        prompt,
    ])

    def add(path, origin, pin=None, commit=None):
        raw = source(path)
        if pin is not None:
            need(digest(raw) == pin, "Source hash mismatch: " + path)
        if commit is not None:
            need(raw == committed(path, commit), "Git source changed: " + path)
        row = dict(path=path, bytes=len(raw), sha256=digest(raw), origin=origin)
        if commit is not None:
            row["commit"] = commit
        rows.append(row)
        parts.append(("\n\n===== FULL SOURCE: " + path + " =====\n"
                      "SHA256: " + row["sha256"] + "\n\n").encode())
        parts.append(raw)
        parts.append(("\n===== END SOURCE: " + path + " =====\n").encode())

    add("reviews/2026-10-02-pro/SNAPSHOT.md", "new_handoff_explanation")
    for name, pin in FOLLOWUP.items():
        add("workspace/research_noon_20261002_v1/" + name,
            "byte_identical_local_followup", pin=pin)
    for row in old["sources"]:
        need(row["commit"] == SCIENCE, "Wrong source commit")
        add(row["path"], "preserved_scientific_record",
            pin=row["sha256"], commit=SCIENCE)
    for path in CODE:
        add(path, "preserved_implementation_source", commit=PARENT)

    analytical = json.loads(source(
        "workspace/research_noon_20261002_v1/PRO_ARITHMETIC_CHECK.json"))
    for path, pin in analytical["reviewed_local_source_sha256"].items():
        need(digest(source("workspace/" + path)) == pin,
             "Analytical-record source pin mismatch: " + path)
    need(len({row["path"] for row in rows}) == len(rows) == 30,
         "Duplicate or missing packet sources")
    packet = b"".join(parts)
    need(len(packet) < 512 * 1024, "Packet exceeds limit; no silent truncation")
    manifest = dict(
        schema="qeq-pro-status-packet-v1", snapshot_parent=PARENT,
        completed_science_snapshot=SCIENCE,
        latest_followup_record_utc=analytical["created_utc"],
        prompt=dict(path="PROMPT_TR.md", bytes=len(prompt), sha256=digest(prompt)),
        sources=rows, source_count=len(rows), packet_bytes=len(packet),
        packet_sha256=digest(packet), complete_raw_evidence=False,
        source_text_truncated=False, new_solver_endpoints_in_handoff=0,
        arithmetic_check_rerun_during_packaging=False,
    )
    return packet, manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    packet_path, manifest_path = HERE / "REVIEW_PACKET.txt", HERE / "PACKET_MANIFEST.json"
    packet, manifest = assemble()
    if args.verify:
        need(packet_path.read_bytes() == packet, "Packet byte mismatch")
        need(json.loads(manifest_path.read_text(encoding="utf8")) == manifest,
             "Manifest mismatch")
    else:
        need(not packet_path.exists() and not manifest_path.exists(), "Refusing overwrite")
        with packet_path.open("xb") as handle:
            handle.write(packet)
        with manifest_path.open("x", encoding="utf8") as handle:
            json.dump(manifest, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
    print(json.dumps(dict(status="VERIFIED" if args.verify else "CREATED",
                         sources=len(manifest["sources"]), bytes=len(packet),
                         sha256=digest(packet), science_executed=False)))


if __name__ == "__main__":
    main()
