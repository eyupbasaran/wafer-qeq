set -euo pipefail
umask 022
bundle=/home/ubuntu/wafer-qeq-d0-v3-candidate-ff4c483.bundle
target=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-ff4c483
state=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-state-ff4c483
expected_bundle_sha=d1364448427872a46cd9793b084873930384039f897da46f55ceb95e05bdc7f7
expected_bundle_bytes=2291722
expected_commit=ff4c483ff65623b959ea6fb80da7bc47398e2fd1
expected_parent=21509899c06e5c7de04e7535b368f2ba3db80915
expected_tree=148fa89fe036b49f7dbdd7f67f492963b1617c8b
test "$(sha256sum "$bundle" | awk '{print $1}')" = "$expected_bundle_sha"
test "$(stat -c '%s' "$bundle")" = "$expected_bundle_bytes"
test ! -e "$target"
test ! -e "$state"
git clone --no-checkout "$bundle" "$target"
git -C "$target" bundle verify "$bundle"
git -C "$target" config core.autocrlf false
git -C "$target" checkout --detach "$expected_commit"
git -C "$target" remote set-url origin https://github.com/eyupbasaran/wafer-qeq.git
test "$(git -C "$target" rev-parse HEAD)" = "$expected_commit"
test "$(git -C "$target" rev-parse HEAD^)" = "$expected_parent"
test "$(git -C "$target" rev-parse 'HEAD^{tree}')" = "$expected_tree"
test "$(git -C "$target" remote get-url origin)" = https://github.com/eyupbasaran/wafer-qeq.git
test "$(git -C "$target" cat-file -t refs/tags/private-g1-exp016-source-v4)" = tag
test "$(git -C "$target" rev-parse refs/tags/private-g1-exp016-source-v4)" = 1954d4da2979b12153c5404548ad7753a5a7e402
test "$(git -C "$target" rev-parse 'refs/tags/private-g1-exp016-source-v4^{commit}')" = 6690c1571445c067ae705d8c18ea8cb67495e21b
test "$(git -C "$target" rev-parse 'refs/tags/private-g1-exp016-source-v4^{tree}')" = 3fabe660644a0c54d6e4ff2752fbf107105d2e6d
test -z "$(git -C "$target" status --porcelain=v1 --untracked-files=all)"
test -z "$(git -C "$target" symbolic-ref -q HEAD || true)"
test -z "$(git -C "$target" tag --points-at HEAD)"
if git -C "$target" show-ref --verify --quiet refs/tags/private-d0-exp016-source-v2; then
  exit 1
fi
if git -C "$target" show-ref --verify --quiet refs/tags/private-d0-exp016-qualified-v2; then
  exit 1
fi
test "$(stat -c '%a' "$target/provenance/d0/exp016-d0-compiler-observation-contract-v3.json")" = 644
test "$(stat -c '%a' "$target/tools/run_exp016_g1l_host_qualification.py")" = 644
test "$(stat -c '%a' "$target/tools/exp016_cslc_version_probe_v1")" = 755
test "$(uname -m)" = x86_64
grep -qx 'ID=ubuntu' /etc/os-release
grep -qx 'VERSION_ID="24.04"' /etc/os-release
python3 -I -c 'import platform, sys; assert platform.python_implementation() == "CPython"; assert sys.version_info[:3] == (3, 12, 3)'
(
  cd "$target"
  printf '%s  %s\n' \
    6d0f2d3600b25e7feaa2283dc2ef03cb598ce94cb88b0586da46f938602ed51b \
    requirements/linux-py312-dev-formal.txt \
    9942c5707c1486dad29df31f73910ae72c559caa2e44fc2c246d66e4202dc62e \
    requirements/linux-py312-runtime-constraints.txt \
    | sha256sum --check --strict -
)
printf 'fresh_amended_checkout_verified=yes\n'
