#!/usr/bin/env bash
set -eu

cd /home/ubuntu/wafer-qeq-d0r3-source-v1
umask 077
exec env \
  -u CMADDR \
  -u CS_IP_ADDR \
  -u APPTAINERENV_CMADDR \
  -u APPTAINERENV_CS_IP_ADDR \
  -u SINGULARITYENV_CMADDR \
  -u SINGULARITYENV_CS_IP_ADDR \
  python3 -I -B tools/run_exp016_d0r3_generic_compat_probe.py \
  --run-name run-001 \
  > /home/ubuntu/wafer-qeq-d0r3-run001-console-v2.log 2>&1
