#!/usr/bin/env bash

set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
evidence_dir="${script_dir}/evidence"
archive="${script_dir}/../009-cg-bicgstab-spd-scaling-evidence-${stamp}.tar.gz"
manifest="${evidence_dir}/compact-files-sha256-${stamp}.txt"

mkdir -p "${evidence_dir}"

# Preserve every script, source, log, command, metadata file, compiled ELF,
# summary, and small simulator record.  The raw simulator stream is omitted
# because it duplicates multiple GiB per solver pair; the original remains on
# the remote host.  Compiled artifacts already copied into results are kept,
# so the duplicate artifact namespace inside the worktree is also omitted.
(
  cd "${script_dir}"
  find . -type f \
    ! -path './evidence/*' \
    ! -path '*/.experiment-runs-scaling/*' \
    ! -path '*/simfab_traces/stream0' \
    -print0 \
    | LC_ALL=C sort -z \
    | xargs -0 sha256sum
) > "${manifest}"

tar -czf "${archive}" \
  --exclude='./evidence/*.tar.gz' \
  --exclude='*/.experiment-runs-scaling/*' \
  --exclude='*/simfab_traces/stream0' \
  -C "${script_dir}" .
sha256sum "${archive}" > "${archive}.sha256"

echo "Compact evidence archive: ${archive}"
echo "Archive checksum: ${archive}.sha256"
echo "Raw simulator stream files remain only in the immutable remote result tree."
