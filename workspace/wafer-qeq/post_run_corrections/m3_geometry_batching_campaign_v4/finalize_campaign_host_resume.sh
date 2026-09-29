#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
export PYTHONDONTWRITEBYTECODE=1

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

readonly repo_root="/home/ubuntu/wafer-qeq"
readonly campaign_root="${repo_root}/results/m3-geometry-batching-campaign-v4"
readonly correction_root="${campaign_root}/postrun-validator-correction"
readonly correction_source="${correction_root}/source"
readonly resume_root="${correction_root}/host-python-resume"
readonly source_root="${repo_root}/post_run_corrections/m3_geometry_batching_campaign_v4"
readonly original_combiner="${repo_root}/experiments/006_cho105_sparse_wse/m3_geometry_campaign.py"
readonly pre_run_manifest="${campaign_root}/logs/PRE_RUN_ARTIFACTS.sha256"
readonly pre_run_anchor="${campaign_root}/logs/PRE_RUN_ARTIFACTS.root.sha256"
readonly failed_combine_log="${campaign_root}/logs/combine-campaign.log"
readonly expected_original_combiner_sha256="07163c4a043881aa1f4b95d318de445742488cc826c779591fedfafb9ca2f743"
readonly expected_pre_correction_tree_sha256="9fbc5cdd0a994ee2174d78ec533010355bd2c41e2afa9c33b52e3160b62ee2f8"
readonly expected_first_attempt_log_sha256="5e460839888263b6ee2621ef00b672ed9f33924cd8b4eba76e68710c3f1a8dd5"

for path in \
  "${campaign_root}" \
  "${correction_root}" \
  "${correction_source}" \
  "${correction_source}/correct_campaign.py" \
  "${correction_source}/validator_correction.json" \
  "${correction_source}/README.md" \
  "${correction_source}/SOURCE_ARTIFACTS.sha256" \
  "${correction_root}/pre-correction-campaign.sha256" \
  "${correction_root}/combine-campaign-corrected.log" \
  "${original_combiner}" \
  "${pre_run_manifest}" \
  "${pre_run_anchor}" \
  "${failed_combine_log}" \
  "${source_root}/finalize_campaign_host_resume.sh"; do
  [[ -e "${path}" && ! -L "${path}" ]] \
    || die "required path is missing or a symlink: ${path}"
done
[[ ! -e "${campaign_root}/result.json" ]] \
  || die "campaign result already exists"
[[ ! -e "${campaign_root}/ARTIFACTS.sha256" ]] \
  || die "campaign artifact manifest already exists"
[[ ! -e "${correction_root}/campaign-verification.json" ]] \
  || die "corrected campaign verification already exists"
[[ ! -e "${resume_root}" && ! -L "${resume_root}" ]] \
  || die "host-Python resume directory already exists"

(
  cd -- "${correction_source}"
  sha256sum --check --strict SOURCE_ARTIFACTS.sha256
) >/dev/null
[[ "$(sha256sum -- "${correction_root}/combine-campaign-corrected.log" | cut -d ' ' -f 1)" \
  == "${expected_first_attempt_log_sha256}" ]] \
  || die "first correction-attempt log changed"
[[ "$(sha256sum -- "${original_combiner}" | cut -d ' ' -f 1)" \
  == "${expected_original_combiner_sha256}" ]] \
  || die "original campaign combiner changed"
[[ "$(sha256sum -- "${correction_root}/pre-correction-campaign.sha256" | cut -d ' ' -f 1)" \
  == "${expected_pre_correction_tree_sha256}" ]] \
  || die "pre-correction campaign snapshot changed"

temporary_verify="$(mktemp /tmp/waferqeq-gate-e-host-resume.XXXXXX)"
cleanup() {
  rm -f -- "${temporary_verify}"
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

emit_pre_correction_manifest > "${temporary_verify}"
cmp -s -- \
  "${correction_root}/pre-correction-campaign.sha256" \
  "${temporary_verify}" \
  || die "raw campaign tree changed after the first correction attempt"
(
  cd -- "${repo_root}"
  sha256sum --check --strict "${pre_run_manifest}"
) >/dev/null
(
  cd -- "${campaign_root}/logs"
  sha256sum --check --strict "${pre_run_anchor}"
) >/dev/null

python_path="$(command -v python3)"
python_real_path="$(realpath -e -- "${python_path}")"
[[ -f "${python_real_path}" && ! -L "${python_real_path}" ]] \
  || die "host Python resolves to an invalid interpreter"
mkdir -- "${resume_root}"
cp -- "${source_root}/finalize_campaign_host_resume.sh" "${resume_root}/"
{
  printf 'execution_role=post-run pure-Python campaign validator only\n'
  printf 'interpreter_command=%s\n' "${python_path}"
  printf 'interpreter_real_path=%s\n' "${python_real_path}"
  printf 'interpreter_sha256=%s\n' \
    "$(sha256sum -- "${python_real_path}" | cut -d ' ' -f 1)"
  printf 'interpreter_version=%s\n' "$(python3 --version 2>&1)"
  printf 'container_fallback_reason=%s\n' \
    "SDK container does not expose the host launcher paths named by PRE_RUN_ARTIFACTS.sha256"
} > "${resume_root}/execution-environment.txt"
chmod a-w -- \
  "${resume_root}/finalize_campaign_host_resume.sh" \
  "${resume_root}/execution-environment.txt"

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

python3 -B "${correction_source}/correct_campaign.py" \
  "${common_args[@]}" \
  --output "${campaign_root}/result.json" \
  2>&1 | tee "${resume_root}/combine-campaign-corrected-host.log"

python3 -B "${correction_source}/correct_campaign.py" \
  "${common_args[@]}" \
  --verify-result "${campaign_root}/result.json" \
  --verification-output "${correction_root}/campaign-verification.json" \
  2>&1 | tee "${resume_root}/verify-campaign-corrected-host.log"

emit_pre_correction_manifest > "${temporary_verify}"
cmp -s -- \
  "${correction_root}/pre-correction-campaign.sha256" \
  "${temporary_verify}" \
  || die "raw campaign files changed during corrected host finalization"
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
) >/dev/null

printf 'CAMPAIGN_RESULT_SHA256=%s\n' \
  "$(sha256sum -- "${campaign_root}/result.json" | cut -d ' ' -f 1)"
printf 'CAMPAIGN_VERIFICATION_SHA256=%s\n' \
  "$(sha256sum -- "${correction_root}/campaign-verification.json" | cut -d ' ' -f 1)"
printf 'ARTIFACTS_MANIFEST_SHA256=%s\n' \
  "$(sha256sum -- "${campaign_root}/ARTIFACTS.sha256" | cut -d ' ' -f 1)"
