#!/usr/bin/env bash
set -euo pipefail

rm -rf out simfab_traces sim.log sim_stats.json simconfig.json

cslc ./layout.csl \
  --arch=wse3 \
  --fabric-dims=8,3 \
  --fabric-offsets=4,1 \
  --params=N:16 \
  --memcpy \
  --channels=1 \
  -o out \
  --out-routes

cs_python run.py --name out
