set -euo pipefail
umask 022
bundle=/home/ubuntu/wafer-qeq-d0-v3-candidate-39e4553734de.bundle
target=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-u022-39e4553734de
state=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-state-u022-39e4553734de
expected=4eac13ba60eb593530555e294c7768691db6909d038aaa4fa7a12425d136ef1b
actual=$(sha256sum "$bundle" | awk '{print $1}')
test "$actual" = "$expected"
test ! -e "$target"
test ! -e "$state"
git clone --no-checkout "$bundle" "$target"
git -C "$target" bundle verify "$bundle"
git -C "$target" config core.autocrlf false
git -C "$target" checkout --detach 39e4553734debf4a60f08a33f578f3b4d287e8cc
git -C "$target" remote set-url origin https://github.com/eyupbasaran/wafer-qeq.git
test "$(git -C "$target" rev-parse HEAD)" = 39e4553734debf4a60f08a33f578f3b4d287e8cc
test "$(git -C "$target" rev-parse HEAD^)" = 21509899c06e5c7de04e7535b368f2ba3db80915
test "$(git -C "$target" rev-parse 'HEAD^{tree}')" = 2e7bd9b8c4a008869625257d3095529cbbe6338a
test "$(git -C "$target" remote get-url origin)" = https://github.com/eyupbasaran/wafer-qeq.git
test "$(git -C "$target" rev-parse refs/tags/private-g1-exp016-source-v4)" = 1954d4da2979b12153c5404548ad7753a5a7e402
test -z "$(git -C "$target" status --porcelain=v1 --untracked-files=all)"
test -z "$(git -C "$target" tag --points-at HEAD)"
test "$(stat -c '%a' "$target/provenance/d0/exp016-d0-compiler-observation-contract-v3.json")" = 644
test "$(stat -c '%a' "$target/tools/run_exp016_g1l_host_qualification.py")" = 644
test "$(stat -c '%a' "$target/tools/exp016_cslc_version_probe_v1")" = 755
printf 'u022_checkout_verified=yes\n'
