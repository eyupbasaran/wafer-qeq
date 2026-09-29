#!/usr/bin/env bash
set -euo pipefail

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

readonly repo_root="/home/ubuntu/wafer-qeq"
readonly campaign_root="${repo_root}/results/m3-geometry-batching-campaign-v4"
readonly source_root="${repo_root}/post_run_corrections/m3_geometry_batching_campaign_v4"
readonly correction_root="${campaign_root}/postrun-validator-correction"
readonly correction_source="${correction_root}/source"
readonly original_combiner="${repo_root}/experiments/006_cho105_sparse_wse/m3_geometry_campaign.py"
readonly cs_python="/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python"
readonly pre_run_manifest="${campaign_root}/logs/PRE_RUN_ARTIFACTS.sha256"
readonly pre_run_anchor="${campaign_root}/logs/PRE_RUN_ARTIFACTS.root.sha256"
readonly failed_combine_log="${campaign_root}/logs/combine-campaign.log"
readonly expected_original_combiner_sha256="07163c4a043881aa1f4b95d318de445742488cc826c779591fedfafb9ca2f743"
readonly expected_pre_correction_tree_sha256="9fbc5cdd0a994ee2174d78ec533010355bd2c41e2afa9c33b52e3160b62ee2f8"
readonly expected_pre_correction_file_count=1352

for path in \
  "${campaign_root}" \
  "${source_root}" \
  "${original_combiner}" \
  "${cs_python}" \
  "${pre_run_manifest}" \
  "${pre_run_anchor}" \
  "${failed_combine_log}"; do
  [[ -e "${path}" && ! -L "${path}" ]] || die "required path is missing or a symlink: ${path}"
done
[[ ! -e "${campaign_root}/result.json" ]] \
  || die "campaign result already exists"
[[ ! -e "${campaign_root}/ARTIFACTS.sha256" ]] \
  || die "campaign artifact manifest already exists"
[[ ! -e "${correction_root}" && ! -L "${correction_root}" ]] \
  || die "post-run correction directory already exists"

[[ "$(find "${campaign_root}/geometries" -type f -path '*/child-records/*.json' | wc -l)" -eq 54 ]] \
  || die "campaign does not contain exactly 54 child records"
[[ "$(find "${campaign_root}/geometries" -type f -path '*/captures/*.npz' | wc -l)" -eq 54 ]] \
  || die "campaign does not contain exactly 54 captures"
[[ "$(find "${campaign_root}/geometries" -mindepth 2 -maxdepth 2 -type f -name result.json | wc -l)" -eq 6 ]] \
  || die "campaign does not contain exactly six geometry results"
[[ "$(find "${campaign_root}/geometries" -mindepth 2 -maxdepth 2 -type f -name verification.json | wc -l)" -eq 6 ]] \
  || die "campaign does not contain exactly six geometry verifications"
[[ -z "$(find "${campaign_root}" -type l -print -quit)" ]] \
  || die "campaign contains a symlink"

(
  cd -- "${repo_root}"
  printf '%s\n' \
    "3f47f7a051d5d870b98b0d970bfa84bee57caa0e05bf17f37e523a7390614ce3  post_run_corrections/m3_geometry_batching_campaign_v4/README.md" \
    "f6aa1f1fab53f0e78a9ca1427e583bdfe92b2e74442e9acebdf8045a4a7d67a8  post_run_corrections/m3_geometry_batching_campaign_v4/validator_correction.json" \
    "3b68358e9313d88b2de02d67d0f1b5a3dc2bdb3ff56a8de5835988e0359294a1  post_run_corrections/m3_geometry_batching_campaign_v4/correct_campaign.py" \
    "${expected_original_combiner_sha256}  experiments/006_cho105_sparse_wse/m3_geometry_campaign.py" \
    | sha256sum --check --strict
)
(
  cd -- "${repo_root}"
  sha256sum --check --strict "${pre_run_manifest}"
) >/dev/null
(
  cd -- "${campaign_root}/logs"
  sha256sum --check --strict "${pre_run_anchor}"
) >/dev/null
for id in r1 r2 r3 r4 r5 r6; do
  cmp -s -- "${pre_run_manifest}" \
    "${campaign_root}/geometries/${id}/logs/PRE_RUN_ARTIFACTS.sha256" \
    || die "${id} pre-run manifest copy differs"
  cmp -s -- "${pre_run_anchor}" \
    "${campaign_root}/geometries/${id}/logs/PRE_RUN_ARTIFACTS.root.sha256" \
    || die "${id} pre-run anchor copy differs"
done

temporary_manifest="$(mktemp /tmp/waferqeq-gate-e-postrun.XXXXXX)"
temporary_verify="$(mktemp /tmp/waferqeq-gate-e-postrun-verify.XXXXXX)"
cleanup() {
  rm -f -- "${temporary_manifest}" "${temporary_verify}"
}
trap cleanup EXIT

emit_pre_correction_manifest() {
  (
    cd -- "${campaign_root}"
    find . -type f \
      ! -path './result.json' \
      ! -path './ARTIFACTS.sha256' \
      ! -path './postrun-validator-correction/*' \
      -print0 \
      | LC_ALL=C sort -z \
      | xargs -0 sha256sum
  )
}

emit_pre_correction_manifest > "${temporary_manifest}"
observed_tree_sha256="$(sha256sum -- "${temporary_manifest}")"
observed_tree_sha256="${observed_tree_sha256%% *}"
[[ "${observed_tree_sha256}" == "${expected_pre_correction_tree_sha256}" ]] \
  || die "pre-correction campaign-tree digest differs"
[[ "$(wc -l < "${temporary_manifest}")" -eq "${expected_pre_correction_file_count}" ]] \
  || die "pre-correction campaign file count differs"

mkdir -- "${correction_root}"
mkdir -- "${correction_source}"
cp -- \
  "${source_root}/README.md" \
  "${source_root}/validator_correction.json" \
  "${source_root}/correct_campaign.py" \
  "${source_root}/finalize_campaign.sh" \
  "${correction_source}/"
cp -- "${temporary_manifest}" \
  "${correction_root}/pre-correction-campaign.sha256"
(
  cd -- "${correction_source}"
  sha256sum -- \
    README.md \
    validator_correction.json \
    correct_campaign.py \
    finalize_campaign.sh \
    > SOURCE_ARTIFACTS.sha256
  sha256sum --check --strict SOURCE_ARTIFACTS.sha256
)
chmod a-w -- \
  "${correction_source}/README.md" \
  "${correction_source}/validator_correction.json" \
  "${correction_source}/correct_campaign.py" \
  "${correction_source}/finalize_campaign.sh" \
  "${correction_source}/SOURCE_ARTIFACTS.sha256" \
  "${correction_root}/pre-correction-campaign.sha256"

campaign_args=()
for id in r1 r2 r3 r4 r5 r6; do
  campaign_args+=(
    "--${id}-result" "${campaign_root}/geometries/${id}/result.json"
    "--${id}-verification" "${campaign_root}/geometries/${id}/verification.json"
  )
done
common_args=(
  --original-combiner "${original_combiner}"
  --correction-record "${correction_source}/validator_correction.json"
  --repository-root "${repo_root}"
  --campaign-root "${campaign_root}"
  --pre-run-manifest "${pre_run_manifest}"
  --pre-run-anchor "${pre_run_anchor}"
  --failed-combine-log "${failed_combine_log}"
  "${campaign_args[@]}"
)

"${cs_python}" -B "${correction_source}/correct_campaign.py" \
  "${common_args[@]}" \
  --output "${campaign_root}/result.json" \
  2>&1 | tee "${correction_root}/combine-campaign-corrected.log"

"${cs_python}" -B "${correction_source}/correct_campaign.py" \
  "${common_args[@]}" \
  --verify-result "${campaign_root}/result.json" \
  --verification-output "${correction_root}/campaign-verification.json" \
  2>&1 | tee "${correction_root}/verify-campaign-corrected.log"

emit_pre_correction_manifest > "${temporary_verify}"
cmp -s -- "${temporary_manifest}" "${temporary_verify}" \
  || die "pre-correction campaign files changed during corrected finalization"
(
  cd -- "${repo_root}"
  sha256sum --check --strict "${pre_run_manifest}"
) >/dev/null
[[ "$(sha256sum -- "${original_combiner}" | cut -d ' ' -f 1)" \
  == "${expected_original_combiner_sha256}" ]] \
  || die "original campaign combiner changed"
[[ -z "$(find "${campaign_root}" -type l -print -quit)" ]] \
  || die "final campaign contains a symlink"

(
  cd -- "${campaign_root}"
  find . -type f ! -path './ARTIFACTS.sha256' -print0 \
    | LC_ALL=C sort -z \
    | xargs -0 sha256sum
) > "${campaign_root}/ARTIFACTS.sha256"
(
  cd -- "${campaign_root}"
  sha256sum --check --strict ARTIFACTS.sha256
)

printf 'CAMPAIGN_RESULT_SHA256=%s\n' \
  "$(sha256sum -- "${campaign_root}/result.json" | cut -d ' ' -f 1)"
printf 'CAMPAIGN_VERIFICATION_SHA256=%s\n' \
  "$(sha256sum -- "${correction_root}/campaign-verification.json" | cut -d ' ' -f 1)"
printf 'ARTIFACTS_MANIFEST_SHA256=%s\n' \
  "$(sha256sum -- "${campaign_root}/ARTIFACTS.sha256" | cut -d ' ' -f 1)"
