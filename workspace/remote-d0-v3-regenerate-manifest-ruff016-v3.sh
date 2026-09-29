set -euo pipefail
umask 022
archive=/home/ubuntu/wafer-qeq-d0-v3-ruff016-source-freeze-v2.tar
target=/home/ubuntu/wafer-qeq-d0-v3-ruff016-freeze-final-ceab6252
output1=/home/ubuntu/exp016-d0-source-manifest-v3-ruff016-final-a.jsonl
output2=/home/ubuntu/exp016-d0-source-manifest-v3-ruff016-final-b.jsonl
expected_sha=6912ca45442557d888aa80c3afd7535b93c225ac34a56ad78841afad41c186c1
expected_bytes=14356480
test "$(sha256sum "$archive" | awk '{print $1}')" = "$expected_sha"
test "$(stat -c '%s' "$archive")" = "$expected_bytes"
test ! -e "$target"
test ! -e "$output1"
test ! -e "$output2"
python3 -I -B - "$archive" <<'PY'
import sys
import tarfile
from pathlib import PurePosixPath

archive = sys.argv[1]
seen = set()
with tarfile.open(archive, "r:") as handle:
    members = handle.getmembers()
    if not members:
        raise SystemExit("empty archive")
    for member in members:
        path = PurePosixPath(member.name)
        if path.is_absolute() or ".." in path.parts or member.name in seen:
            raise SystemExit(f"unsafe archive path: {member.name!r}")
        if not (member.isfile() or member.isdir()):
            raise SystemExit(f"unsafe archive member type: {member.name!r}")
        seen.add(member.name)
print(f"safe_archive_members={len(members)}")
PY
install -d -m 700 "$target"
tar --extract \
  --file "$archive" \
  --directory "$target" \
  --no-same-owner \
  --no-same-permissions
test "$(stat -c '%a' "$target/provenance/d0/exp016-d0-compiler-observation-contract-v3.json")" = 644
test "$(stat -c '%a' "$target/tools/run_exp016_g1l_host_qualification.py")" = 644
test "$(stat -c '%a' "$target/tools/exp016_cslc_version_probe_v1")" = 755
python3 -I -B "$target/tools/build_exp016_g1_source_manifest.py" \
  --workspace "$target" \
  --contract-path provenance/d0/exp016-d0-compiler-observation-contract-v3.json \
  --manifest-path provenance/d0/exp016-d0-source-manifest-v3.jsonl \
  --output "$output1"
python3 -I -B "$target/tools/build_exp016_g1_source_manifest.py" \
  --workspace "$target" \
  --contract-path provenance/d0/exp016-d0-compiler-observation-contract-v3.json \
  --manifest-path provenance/d0/exp016-d0-source-manifest-v3.jsonl \
  --output "$output2"
cmp "$output1" "$output2"
python3 -I -B - "$output1" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes()
rows = [json.loads(line) for line in raw.decode("ascii").splitlines()]
header, records = rows[0], rows[1:]
if len(records) != 245 or header["entry_count"] != 245:
    raise SystemExit("manifest record count differs")
executables = [row["path"] for row in records if row["mode"] == "100755"]
if executables != ["tools/exp016_cslc_version_probe_v1"]:
    raise SystemExit("manifest executable closure differs")
print(f"manifest_sha256={hashlib.sha256(raw).hexdigest()}")
print(f"manifest_records_sha256={header['records_sha256']}")
print(f"manifest_bytes={len(raw)}")
print(f"manifest_records={len(records)}")
print(f"sole_executable={executables[0]}")
PY
