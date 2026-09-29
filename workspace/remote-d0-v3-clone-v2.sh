set -euo pipefail
bundle=/home/ubuntu/wafer-qeq-d0-v3-candidate-39e4553734de.bundle
target=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-39e4553734de
expected=4eac13ba60eb593530555e294c7768691db6909d038aaa4fa7a12425d136ef1b
actual=$(sha256sum "$bundle" | awk '{print $1}')
bytes=$(stat -c '%s' "$bundle")
printf 'bundle_sha256=%s\nbundle_bytes=%s\n' "$actual" "$bytes"
[ "$actual" = "$expected" ]
[ "$bytes" = 2290920 ]
if [ -e "$target" ]; then
  printf 'refusing_existing_target=%s\n' "$target" >&2
  exit 42
fi
git clone --no-checkout "$bundle" "$target"
git -C "$target" bundle verify "$bundle"
git -C "$target" config core.autocrlf false
git -C "$target" checkout --detach 39e4553734debf4a60f08a33f578f3b4d287e8cc
git -C "$target" remote set-url origin https://github.com/eyupbasaran/wafer-qeq.git
printf 'commit=%s\n' "$(git -C "$target" rev-parse HEAD)"
printf 'parent=%s\n' "$(git -C "$target" rev-parse HEAD^)"
printf 'tree=%s\n' "$(git -C "$target" rev-parse 'HEAD^{tree}')"
printf 'origin=%s\n' "$(git -C "$target" remote get-url origin)"
printf 'g1_tag_object=%s\n' "$(git -C "$target" rev-parse refs/tags/private-g1-exp016-source-v4)"
printf 'status_begin\n'
git -C "$target" status --short
printf 'status_end\n'
printf 'head_tags_begin\n'
git -C "$target" tag --points-at HEAD
printf 'head_tags_end\n'
