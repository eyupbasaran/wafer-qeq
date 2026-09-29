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
target=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-u022-39e4553734de
state=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-state-u022-39e4553734de
venv="$state/venv"
expected_commit=39e4553734debf4a60f08a33f578f3b4d287e8cc
expected_tree=2e7bd9b8c4a008869625257d3095529cbbe6338a
test -x "$venv/bin/python"
test "$(git -C "$target" rev-parse HEAD)" = "$expected_commit"
test "$(git -C "$target" rev-parse 'HEAD^{tree}')" = "$expected_tree"
test -z "$(git -C "$target" status --porcelain=v1 --untracked-files=all)"
test -z "$(git -C "$target" symbolic-ref -q HEAD || true)"
test -z "$(git -C "$target" tag --points-at HEAD)"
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
