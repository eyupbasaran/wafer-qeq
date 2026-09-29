#!/usr/bin/env bash
set -euo pipefail

rm -rf out simfab_traces sim.log sim_stats.json simconfig.json

./commands_wse3.sh
