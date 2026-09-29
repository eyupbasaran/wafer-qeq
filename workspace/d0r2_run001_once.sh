#!/usr/bin/env bash
set -u

umask 077
qualification=/home/ubuntu/wafer-qeq-d0r2-qualification-cbc8dd15
stdout_path="$qualification/d0r2-run-001.stdout"
stderr_path="$qualification/d0r2-run-001.stderr"
exit_path="$qualification/d0r2-run-001.exit-status"
started_path="$qualification/d0r2-run-001.started-utc"
finished_path="$qualification/d0r2-run-001.finished-utc"

for path in \
  "$stdout_path" \
  "$stderr_path" \
  "$exit_path" \
  "$started_path" \
  "$finished_path"; do
  if [[ -e "$path" || -L "$path" ]]; then
    exit 125
  fi
done

date -u +%Y-%m-%dT%H:%M:%SZ > "$started_path"
cd /home/ubuntu/wafer-qeq-d0r2-source-v2 || exit 126

env -u CMADDR -u CS_IP_ADDR \
  -u APPTAINERENV_CMADDR -u APPTAINERENV_CS_IP_ADDR \
  -u SINGULARITYENV_CMADDR -u SINGULARITYENV_CS_IP_ADDR \
  python3 -I -B tools/run_exp016_d0r2_generic_compat_probe.py --run-name run-001 \
  > "$stdout_path" 2> "$stderr_path"
status=$?

printf '%s\n' "$status" > "$exit_path"
date -u +%Y-%m-%dT%H:%M:%SZ > "$finished_path"
exit "$status"
