"""Additive private archival copy after closure, with no new experiment."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

R = Path(__file__).resolve().parent
W = R.parent
REPO = W / "github_publication_20260929_v1/repository"
DEST = "research/2026-10-02-window-closure"
BRANCH = "research/openmm-review-handoff-20261002-v1"
HEAD = "6376eeb9e0891e208cd02cc82eb3ba0b70e6ac91"
GH = "C:/Program Files/GitHub CLI/gh.exe"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(name, args):
    with (R / (name + ".command.json")).open("x", encoding="utf-8") as stream:
        json.dump({"utc": dt.datetime.now(dt.timezone.utc).isoformat(), "args": args}, stream, indent=2)
    with (R / (name + ".stdout")).open("xb") as out, (R / (name + ".stderr")).open("xb") as err:
        result = subprocess.run(args, cwd=REPO, stdout=out, stderr=err, timeout=45)
    if result.returncode:
        raise SystemExit(name + " failed; inspect recorded state before any recovery")
    return (R / (name + ".stdout")).read_text(encoding="utf-8").rstrip("\r\n")


def refs(text):
    return dict((line.split("\t")[1], line.split("\t")[0]) for line in text.splitlines())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["stage", "publish"])
    args = parser.parse_args()
    assert dt.datetime.now(dt.timezone.utc) >= dt.datetime(2026, 10, 2, 9, tzinfo=dt.timezone.utc)
    assert json.loads((R / "CLOSURE.json").read_text(encoding="utf-8"))["status"] == "WINDOW_CLOSED_CHECKS_PASSED"
    if args.phase == "stage":
        assert run("stage-head", ["git", "rev-parse", "HEAD"]) == HEAD
        assert run("stage-clean", ["git", "status", "--porcelain", "--untracked-files=all"]) == ""
        baseline = refs(run("stage-refs", ["git", "ls-remote", "--heads", "--tags", "origin"]))
        assert baseline["refs/heads/main"] == baseline["refs/heads/" + BRANCH] == HEAD
        dest = REPO / DEST
        dest.mkdir(exist_ok=False)
        copied = []
        sources = [R / name for name in ["OUTCOME_TR.md", "CLOSURE.json", "close.py", "archive_closure.py"]]
        sources += [W / "openmm_review_addendum_publication_20261002_v1/PUBLICATION_RECEIPT.json"]
        for source in sources:
            name = "PREVIOUS_UPLOAD_RECEIPT.json" if source.name == "PUBLICATION_RECEIPT.json" else source.name
            target = dest / name
            shutil.copyfile(source, target)
            assert sha(source) == sha(target)
            copied.append({"source": source.relative_to(W).as_posix(), "target": target.relative_to(REPO).as_posix(),
                           "bytes": source.stat().st_size, "sha256": sha(source)})
        stage = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(), "baseline_refs": baseline,
                 "files": copied, "scope": "Named closure payloads only; previous scientific evidence unchanged"}
        for target in [R / "STAGE_RECEIPT.json", dest / "MANIFEST.json"]:
            with target.open("x", encoding="utf-8") as stream:
                json.dump(stage, stream, indent=2)
        print(json.dumps({"status": "CLOSURE_STAGED", "files": len(copied)}))
        return
    stage = json.loads((R / "STAGE_RECEIPT.json").read_text())
    for item in stage["files"]:
        assert sha(REPO / item["target"]) == item["sha256"]
    assert run("publish-private", [GH, "api", "repos/eyupbasaran/wafer-qeq", "--jq", ".private"]) == "true"
    assert run("publish-head", ["git", "rev-parse", "HEAD"]) == HEAD
    assert run("publish-branch", ["git", "branch", "--show-current"]) == BRANCH
    for line in run("publish-status", ["git", "status", "--porcelain", "--untracked-files=all"]).splitlines():
        path = line[3:]
        assert path in ["README.md", "PUBLICATION_STATUS.md"] or path.startswith(DEST + "/"), path
    before = refs(run("publish-refs-before", ["git", "ls-remote", "--heads", "--tags", "origin"]))
    assert before == stage["baseline_refs"]
    run("publish-add", ["git", "add", "--", "README.md", "PUBLICATION_STATUS.md", DEST])
    run("publish-commit", ["git", "commit", "-m", "Close authorized noon research window and preserve verified outcome"])
    new_head = run("publish-new-head", ["git", "rev-parse", "HEAD"])
    assert run("publish-clean", ["git", "status", "--porcelain"]) == ""
    run("publish-push", ["git", "push", "--atomic", "origin", "HEAD:refs/heads/main", "HEAD:refs/heads/" + BRANCH])
    after = refs(run("publish-refs-after", ["git", "ls-remote", "--heads", "--tags", "origin"]))
    assert after["refs/heads/main"] == after["refs/heads/" + BRANCH] == new_head
    assert set(after) == set(before)
    assert all(after[key] == value for key, value in before.items() if key not in ["refs/heads/main", "refs/heads/" + BRANCH])
    receipt = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(), "status": "PRIVATE_CLOSURE_FAST_FORWARD_VERIFIED",
               "commit": new_head, "branch": BRANCH, "payloads": len(stage["files"]),
               "all_other_branches_and_tags_unchanged": True, "release_changes_attempted": 0,
               "scope": "Post-deadline custody and status only; no new science or public contact"}
    with (R / "PUBLICATION_RECEIPT.json").open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
