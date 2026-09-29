set -euo pipefail
target=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-39e4553734de
state=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-state-39e4553734de
expected_commit=39e4553734debf4a60f08a33f578f3b4d287e8cc
expected_parent=21509899c06e5c7de04e7535b368f2ba3db80915
expected_tree=2e7bd9b8c4a008869625257d3095529cbbe6338a
expected_origin=https://github.com/eyupbasaran/wafer-qeq.git
expected_g1_tag=1954d4da2979b12153c5404548ad7753a5a7e402
test "$(git -C "$target" rev-parse HEAD)" = "$expected_commit"
test "$(git -C "$target" rev-parse HEAD^)" = "$expected_parent"
test "$(git -C "$target" rev-parse 'HEAD^{tree}')" = "$expected_tree"
test "$(git -C "$target" remote get-url origin)" = "$expected_origin"
test "$(git -C "$target" rev-parse refs/tags/private-g1-exp016-source-v4)" = "$expected_g1_tag"
test -z "$(git -C "$target" status --porcelain=v1 --untracked-files=all)"
test -z "$(git -C "$target" symbolic-ref -q HEAD || true)"
test -z "$(git -C "$target" tag --points-at HEAD)"
if git -C "$target" show-ref --verify --quiet refs/tags/private-d0-exp016-source-v2; then
  exit 1
fi
if git -C "$target" show-ref --verify --quiet refs/tags/private-d0-exp016-qualified-v2; then
  exit 1
fi
if [ -e "$state" ]; then
  printf 'refusing_existing_state=%s\n' "$state" >&2
  exit 42
fi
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
printf 'isolated_checkout_verified=yes\n'
printf 'state_absent=yes\n'
python3 -VV
git --version
