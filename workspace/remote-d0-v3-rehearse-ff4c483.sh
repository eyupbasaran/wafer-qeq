set -euo pipefail
export LANG=C.UTF-8
export LC_ALL=C.UTF-8
export TZ=UTC
export PYTHONHASHSEED=0
export PYTHONDONTWRITEBYTECODE=1
export PYTHONNOUSERSITE=1
export PYTHONUTF8=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export PIP_CONFIG_FILE=/dev/null
export PIP_DISABLE_PIP_VERSION_CHECK=1
export PIP_NO_INPUT=1
export PIP_NO_CACHE_DIR=1
export PIP_INDEX_URL=https://pypi.org/simple
export PIP_EXTRA_INDEX_URL=
export PIP_FIND_LINKS=
export PIP_TRUSTED_HOST=
target=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-ff4c483
state=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-state-ff4c483
venv="$state/venv"
expected_commit=ff4c483ff65623b959ea6fb80da7bc47398e2fd1
expected_parent=21509899c06e5c7de04e7535b368f2ba3db80915
expected_tree=148fa89fe036b49f7dbdd7f67f492963b1617c8b
expected_contract=2a80ab30bf14f73ca28bd2ac32cd0a899c6d34cd5d7242d068b2245ee1ec3a18
expected_manifest=bf522cc91d88eaf14e687e070f719eebb2137473603e177ec6c128b7eefe1057
test -x "$venv/bin/python"
test "$(git -C "$target" rev-parse HEAD)" = "$expected_commit"
test "$(git -C "$target" rev-parse HEAD^)" = "$expected_parent"
test "$(git -C "$target" rev-parse 'HEAD^{tree}')" = "$expected_tree"
test -z "$(git -C "$target" status --porcelain=v1 --untracked-files=all)"
test -z "$(git -C "$target" symbolic-ref -q HEAD || true)"
test -z "$(git -C "$target" tag --points-at HEAD)"
test "$(sha256sum "$target/provenance/d0/exp016-d0-compiler-observation-contract-v3.json" | awk '{print $1}')" = "$expected_contract"
test "$(sha256sum "$target/provenance/d0/exp016-d0-source-manifest-v3.jsonl" | awk '{print $1}')" = "$expected_manifest"
test ! -e /home/ubuntu/wafer-qeq-evidence/exp016-d0/run-001/attempt.claim
for replica in 1 2 3; do
  evidence_dir="$state/replica-$replica"
  test ! -e "$evidence_dir"
  install -d -m 700 "$evidence_dir"
  {
    printf 'SCHEMA=waferqeq.exp016.d0-source-host-provenance.v1\n'
    printf 'QUALIFYING=false\n'
    printf 'REHEARSAL=true\n'
    printf 'CHECKOUT_UMASK=0022\n'
    printf 'MATRIX_REPLICA=%s\n' "$replica"
    uname -a
    cat /etc/os-release
    "$venv/bin/python" -VV
    git --version
    printf 'GIT_HEAD=%s\n' "$(git -C "$target" rev-parse HEAD)"
    printf '%s\n' GIT_STATUS_PORCELAIN_BEGIN
    git -C "$target" status --porcelain=v1 --untracked-files=all
    printf '%s\n' GIT_STATUS_PORCELAIN_END
  } > "$evidence_dir/exp016-d0-source-host-provenance.txt" 2>&1
  "$venv/bin/python" -I -m pip list --format=freeze \
    | LC_ALL=C sort \
    > "$evidence_dir/exp016-d0-source-installed-packages.txt"
  (
    cd "$target"
    umask 077
    "$venv/bin/python" -I -B \
      tools/run_exp016_d0_source_gate.py \
      --workspace "$target" \
      --contract provenance/d0/exp016-d0-compiler-observation-contract-v3.json \
      --receipt "$evidence_dir/exp016-d0-source-v3.receipt.json" \
      --mode pretag
    "$venv/bin/python" -I -B \
      tools/verify_exp016_d0_source_receipt.py \
      --receipt "$evidence_dir/exp016-d0-source-v3.receipt.json" \
      --workspace "$target" \
      > "$evidence_dir/exp016-d0-source-v3.outer-result.json"
  )
  digest_path="$evidence_dir/exp016-d0-source-v3.external.sha256"
  test ! -e "$digest_path"
  (set -o noclobber; : > "$digest_path")
  for name in \
    exp016-d0-source-v3.receipt.json \
    exp016-d0-source-v3.junit.xml \
    exp016-d0-source-v3.stdout.txt \
    exp016-d0-source-v3.stderr.txt \
    exp016-d0-source-v3.outer-result.json; do
    test ! -L "$evidence_dir/$name"
    test -f "$evidence_dir/$name"
    (cd "$evidence_dir" && sha256sum -- "$name") >> "$digest_path"
  done
  test "$(wc -l < "$digest_path" | tr -d '[:space:]')" -eq 5
  (
    cd "$evidence_dir"
    sha256sum --check --strict exp016-d0-source-v3.external.sha256
  )
  for name in \
    exp016-d0-source-v3.receipt.json \
    exp016-d0-source-v3.junit.xml \
    exp016-d0-source-v3.stdout.txt \
    exp016-d0-source-v3.stderr.txt \
    exp016-d0-source-v3.outer-result.json \
    exp016-d0-source-v3.external.sha256 \
    exp016-d0-source-host-provenance.txt \
    exp016-d0-source-installed-packages.txt; do
    test ! -L "$evidence_dir/$name"
    test -f "$evidence_dir/$name"
  done
  test "$(find "$evidence_dir" -mindepth 1 -maxdepth 1 -type f -printf x | wc -c)" -eq 8
  test "$(find "$evidence_dir" -mindepth 1 -maxdepth 1 ! -type f -printf x | wc -c)" -eq 0
  "$venv/bin/python" -I -B - \
    "$evidence_dir/exp016-d0-source-v3.receipt.json" \
    "$evidence_dir/exp016-d0-source-v3.outer-result.json" \
    "$replica" <<'PY'
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

receipt_path = Path(sys.argv[1])
outer_path = Path(sys.argv[2])
replica = sys.argv[3]
receipt = json.loads(receipt_path.read_text("ascii"))
outer = json.loads(outer_path.read_text("ascii"))
assert receipt["status"] == "pass"
assert receipt["outcome"] == "source-qualified"
assert receipt["errors"] == []
assert [item["name"] for item in receipt["commands"]] == [
    "ruff-check",
    "ruff-format-check",
    "pytest",
]
assert all(item["returncode"] == 0 for item in receipt["commands"])
assert all(not item["timed_out"] for item in receipt["commands"])
assert all(item["execution_error"] is None for item in receipt["commands"])
assert outer["status"] == "qualified"
assert outer["source_qualified"] is True
assert outer["live_workspace_verified"] is True
assert outer["mode"] == "pretag"
root = ET.parse(receipt_path.with_name("exp016-d0-source-v3.junit.xml")).getroot()
tests = sum(int(node.attrib.get("tests", "0")) for node in root.iter("testsuite"))
failures = sum(int(node.attrib.get("failures", "0")) for node in root.iter("testsuite"))
errors = sum(int(node.attrib.get("errors", "0")) for node in root.iter("testsuite"))
assert tests > 0 and failures == 0 and errors == 0
print(f"replica_{replica}_verified_tests={tests}")
PY
  printf 'replica_%s_receipt_sha256=%s\n' \
    "$replica" \
    "$(sha256sum "$evidence_dir/exp016-d0-source-v3.receipt.json" | awk '{print $1}')"
  printf 'replica_%s_outer_sha256=%s\n' \
    "$replica" \
    "$(sha256sum "$evidence_dir/exp016-d0-source-v3.outer-result.json" | awk '{print $1}')"
done
test "$(git -C "$target" rev-parse HEAD)" = "$expected_commit"
test "$(git -C "$target" rev-parse 'HEAD^{tree}')" = "$expected_tree"
test -z "$(git -C "$target" status --porcelain=v1 --untracked-files=all)"
test ! -e /home/ubuntu/wafer-qeq-evidence/exp016-d0/run-001/attempt.claim
printf 'three_replica_source_rehearsal=pass\n'
printf 'real_d0_claim_unconsumed=yes\n'
