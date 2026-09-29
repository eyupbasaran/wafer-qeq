#!/usr/bin/env bash
set -euo pipefail

export LC_ALL=C
export GIT_OPTIONAL_LOCKS=0
umask 000

readonly RUN_ROOT=/home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001
readonly SOURCE_REPO=/home/ubuntu/wafer-qeq-d0r3-source-v1
readonly CLOSURE_NAME=exp016-d0r3-compat-v1-run-001-record-v1.json
readonly CLOSURE_PATH="${SOURCE_REPO}/provenance/d0r3/${CLOSURE_NAME}"
readonly SUCCESS_LOG=/home/ubuntu/wafer-qeq-d0r3-run001-console-v2.log
readonly PRE_SOURCE_FAILURE_LOG=/home/ubuntu/wafer-qeq-d0r3-run001-console.log
readonly LAUNCHER=/home/ubuntu/waferqeq-d0r3-run001-launch-v2.sh
readonly SOURCE_TAG=private-d0r3-exp016-compat-source-v1
readonly SOURCE_TAG_OBJECT=45508a4d90eab5cc6bfd3444ba11289f82680126
readonly SOURCE_COMMIT=8e870e16eb46ba2b476e19769ecaebf61754baae
readonly SOURCE_TREE=54d98f86bc632ce5077037640037be4f8fda4758
readonly ARCHIVE_DIR=/home/ubuntu/wafer-qeq-evidence-archives/exp016-d0r3-compat-v1-run-001-seal-v2
readonly ARCHIVE_NAME=exp016-d0r3-compat-v1-run-001-full-evidence-seal-v2.tar.gz
readonly BUNDLE_NAME=exp016-d0r3-compat-source-tag-seal-v2.bundle
readonly INVENTORY_PRE_NAME=exp016-d0r3-compat-v1-run-001-inventory-pre-seal-v2.tsv
readonly INVENTORY_POST_NAME=exp016-d0r3-compat-v1-run-001-inventory-post-seal-v2.tsv

die() {
  printf 'seal-error: %s\n' "$*" >&2
  exit 1
}

require_regular_file() {
  local path=$1
  [[ -f "$path" && ! -L "$path" ]] || die "required regular file missing or unsafe: ${path}"
  [[ $(stat -c '%h' -- "$path") == 1 ]] || die "required file has unexpected link count: ${path}"
}

emit_entry() {
  local source_path=$1
  local logical_path=$2
  local mode size digest

  [[ "$logical_path" != /* && "$logical_path" != *$'\n'* && "$logical_path" != *$'\t'* ]] \
    || die "unsafe logical path: ${logical_path}"
  mode=$(stat -c '%a' -- "$source_path")
  if [[ -d "$source_path" && ! -L "$source_path" ]]; then
    printf 'd\t0%s\t0\t-\t%s\n' "$mode" "$logical_path"
  elif [[ -f "$source_path" && ! -L "$source_path" ]]; then
    size=$(stat -c '%s' -- "$source_path")
    digest=$(sha256sum -- "$source_path")
    digest=${digest%% *}
    printf 'f\t0%s\t%s\t%s\t%s\n' "$mode" "$size" "$digest" "$logical_path"
  else
    die "link or special object forbidden: ${source_path}"
  fi
}

emit_inventory_header() {
  printf 'schema\twaferqeq.exp016.d0r3-full-evidence-inventory.v1\n'
  printf 'version\t1\n'
  printf 'source_tag\t%s\n' "$SOURCE_TAG"
  printf 'source_tag_object\t%s\n' "$SOURCE_TAG_OBJECT"
  printf 'source_commit\t%s\n' "$SOURCE_COMMIT"
  printf 'source_tree\t%s\n' "$SOURCE_TREE"
  printf 'columns\ttype\\tmode\\tsize_bytes\\tsha256\\tpath\n'
}

inventory_live() {
  local path relative
  emit_inventory_header
  while IFS= read -r path; do
    if [[ "$path" == "$RUN_ROOT" ]]; then
      relative=run-001
    else
      relative="run-001/${path#"${RUN_ROOT}/"}"
    fi
    emit_entry "$path" "$relative"
  done < <(find "$RUN_ROOT" -print | sort)
  emit_entry "$CLOSURE_PATH" "$CLOSURE_NAME"
  emit_entry "$SUCCESS_LOG" "$(basename "$SUCCESS_LOG")"
  emit_entry "$PRE_SOURCE_FAILURE_LOG" "$(basename "$PRE_SOURCE_FAILURE_LOG")"
  emit_entry "$LAUNCHER" "$(basename "$LAUNCHER")"
}

inventory_extracted() {
  local extraction_root=$1
  local extracted_run="${extraction_root}/run-001"
  local path relative
  emit_inventory_header
  while IFS= read -r path; do
    if [[ "$path" == "$extracted_run" ]]; then
      relative=run-001
    else
      relative="run-001/${path#"${extracted_run}/"}"
    fi
    emit_entry "$path" "$relative"
  done < <(find "$extracted_run" -print | sort)
  emit_entry "${extraction_root}/${CLOSURE_NAME}" "$CLOSURE_NAME"
  emit_entry "${extraction_root}/$(basename "$SUCCESS_LOG")" "$(basename "$SUCCESS_LOG")"
  emit_entry "${extraction_root}/$(basename "$PRE_SOURCE_FAILURE_LOG")" "$(basename "$PRE_SOURCE_FAILURE_LOG")"
  emit_entry "${extraction_root}/$(basename "$LAUNCHER")" "$(basename "$LAUNCHER")"
}

[[ -d "$RUN_ROOT" && ! -L "$RUN_ROOT" ]] || die "campaign root missing or unsafe"
require_regular_file "$CLOSURE_PATH"
require_regular_file "$SUCCESS_LOG"
require_regular_file "$PRE_SOURCE_FAILURE_LOG"
require_regular_file "$LAUNCHER"

[[ $(sha256sum "$CLOSURE_PATH" | cut -d' ' -f1) == c40a392de53c3abc3da343d4264914d7e52a9224fddd22f1397d1dd0bed6cd40 ]] \
  || die "closure identity differs"
[[ $(sha256sum "$LAUNCHER" | cut -d' ' -f1) == dd5fd4bc39c66a4f71c27e5a40a27da4a196f12a85bbcb323451e507acc89cb3 ]] \
  || die "launcher identity differs"
[[ $(sha256sum "$SUCCESS_LOG" | cut -d' ' -f1) == f6cd9b37437f0a3a49cbdf8b5e5716cbde8aeab4e2d2b8c535fb2d08b7c258d0 ]] \
  || die "successful console log identity differs"
[[ $(sha256sum "$PRE_SOURCE_FAILURE_LOG" | cut -d' ' -f1) == d174ccb9407f41fbf8c334e5d6500f77bba9ad97d47ed94b0decbb2f2b39fd39 ]] \
  || die "pre-source failure log identity differs"
[[ $(git -C "$SOURCE_REPO" rev-parse HEAD) == "$SOURCE_COMMIT" ]] || die "source commit differs"
[[ $(git -C "$SOURCE_REPO" rev-parse 'HEAD^{tree}') == "$SOURCE_TREE" ]] || die "source tree differs"
[[ $(git -C "$SOURCE_REPO" rev-parse "refs/tags/${SOURCE_TAG}^{tag}") == "$SOURCE_TAG_OBJECT" ]] \
  || die "source tag object differs"
[[ $(git -C "$SOURCE_REPO" rev-parse "refs/tags/${SOURCE_TAG}^{commit}") == "$SOURCE_COMMIT" ]] \
  || die "source tag target differs"
[[ $(git -C "$SOURCE_REPO" status --porcelain=v1) == "?? provenance/d0r3/${CLOSURE_NAME}" ]] \
  || die "retired source checkout has unexpected changes"

mkdir -m 0700 -- "$ARCHIVE_DIR" || die "archive directory already exists"
readonly ARCHIVE_PATH="${ARCHIVE_DIR}/${ARCHIVE_NAME}"
readonly BUNDLE_PATH="${ARCHIVE_DIR}/${BUNDLE_NAME}"
readonly INVENTORY_PRE_PATH="${ARCHIVE_DIR}/${INVENTORY_PRE_NAME}"
readonly INVENTORY_POST_PATH="${ARCHIVE_DIR}/${INVENTORY_POST_NAME}"
readonly WORK_DIR="${ARCHIVE_DIR}/.seal-work"
mkdir -m 0700 -- "$WORK_DIR"

inventory_live > "${WORK_DIR}/inventory-pre.tsv"

tar --sort=name --format=gnu --mtime=@0 --owner=0 --group=0 --numeric-owner \
  -cf "${WORK_DIR}/evidence.tar" \
  -C "$(dirname "$RUN_ROOT")" run-001 \
  -C "$(dirname "$CLOSURE_PATH")" "$CLOSURE_NAME" \
  -C /home/ubuntu "$(basename "$SUCCESS_LOG")" \
  -C /home/ubuntu "$(basename "$PRE_SOURCE_FAILURE_LOG")" \
  -C /home/ubuntu "$(basename "$LAUNCHER")"
gzip -n -9 -c "${WORK_DIR}/evidence.tar" > "${WORK_DIR}/${ARCHIVE_NAME}"

mkdir -m 0700 -- "${WORK_DIR}/extract"
tar -xzf "${WORK_DIR}/${ARCHIVE_NAME}" -C "${WORK_DIR}/extract"
inventory_extracted "${WORK_DIR}/extract" > "${WORK_DIR}/inventory-extracted.tsv"
cmp --silent "${WORK_DIR}/inventory-pre.tsv" "${WORK_DIR}/inventory-extracted.tsv" \
  || die "archive extraction inventory differs"

inventory_live > "${WORK_DIR}/inventory-post.tsv"
cmp --silent "${WORK_DIR}/inventory-pre.tsv" "${WORK_DIR}/inventory-post.tsv" \
  || die "live evidence changed during archive creation"

git -C "$SOURCE_REPO" bundle create "${WORK_DIR}/${BUNDLE_NAME}" "refs/tags/${SOURCE_TAG}"
git -C "$SOURCE_REPO" bundle verify "${WORK_DIR}/${BUNDLE_NAME}" >/dev/null
[[ $(git bundle list-heads "${WORK_DIR}/${BUNDLE_NAME}" "refs/tags/${SOURCE_TAG}" | awk '{print $1}') == "$SOURCE_TAG_OBJECT" ]] \
  || die "bundle tag object differs"

mv -- "${WORK_DIR}/${ARCHIVE_NAME}" "$ARCHIVE_PATH"
mv -- "${WORK_DIR}/${BUNDLE_NAME}" "$BUNDLE_PATH"
mv -- "${WORK_DIR}/inventory-pre.tsv" "$INVENTORY_PRE_PATH"
mv -- "${WORK_DIR}/inventory-post.tsv" "$INVENTORY_POST_PATH"

sha256sum "$ARCHIVE_PATH" | sed "s#  ${ARCHIVE_PATH}#  ${ARCHIVE_NAME}#" > "${ARCHIVE_PATH}.sha256"
sha256sum "$BUNDLE_PATH" | sed "s#  ${BUNDLE_PATH}#  ${BUNDLE_NAME}#" > "${BUNDLE_PATH}.sha256"
sha256sum "$INVENTORY_PRE_PATH" | sed "s#  ${INVENTORY_PRE_PATH}#  ${INVENTORY_PRE_NAME}#" > "${INVENTORY_PRE_PATH}.sha256"
sha256sum "$INVENTORY_POST_PATH" | sed "s#  ${INVENTORY_POST_PATH}#  ${INVENTORY_POST_NAME}#" > "${INVENTORY_POST_PATH}.sha256"
chmod 0600 -- "$ARCHIVE_PATH" "$BUNDLE_PATH" "$INVENTORY_PRE_PATH" "$INVENTORY_POST_PATH" \
  "${ARCHIVE_PATH}.sha256" "${BUNDLE_PATH}.sha256" \
  "${INVENTORY_PRE_PATH}.sha256" "${INVENTORY_POST_PATH}.sha256"

rm -rf -- "$WORK_DIR"

printf 'sealed_archive\t'
sha256sum "$ARCHIVE_PATH"
printf 'source_bundle\t'
sha256sum "$BUNDLE_PATH"
printf 'inventory_pre\t'
sha256sum "$INVENTORY_PRE_PATH"
printf 'inventory_post\t'
sha256sum "$INVENTORY_POST_PATH"
printf 'archive_size_bytes\t%s\n' "$(stat -c '%s' "$ARCHIVE_PATH")"
printf 'bundle_size_bytes\t%s\n' "$(stat -c '%s' "$BUNDLE_PATH")"
printf 'seal_status\tverified\n'
