#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu

PINNED_COMMIT=c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf

if [ "$#" -ne 1 ]; then
  echo "usage: $0 /path/to/lammps" >&2
  exit 2
fi

LAMMPS_ROOT=$1
HERE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

if [ ! -f "$LAMMPS_ROOT/src/REAXFF/fix_qeq_reaxff.cpp" ]; then
  echo "not a LAMMPS source tree with the REAXFF package: $LAMMPS_ROOT" >&2
  exit 1
fi

ACTUAL_COMMIT=$(git -C "$LAMMPS_ROOT" rev-parse HEAD)
if [ "$ACTUAL_COMMIT" != "$PINNED_COMMIT" ]; then
  echo "refusing unsupported LAMMPS commit: $ACTUAL_COMMIT" >&2
  echo "required: $PINNED_COMMIT" >&2
  exit 1
fi

install -m 0644 "$HERE/src/REAXFF/fix_qeq_reaxff_export.h" \
  "$LAMMPS_ROOT/src/REAXFF/fix_qeq_reaxff_export.h"
install -m 0644 "$HERE/src/REAXFF/fix_qeq_reaxff_export.cpp" \
  "$LAMMPS_ROOT/src/REAXFF/fix_qeq_reaxff_export.cpp"

echo "overlay installed for $PINNED_COMMIT"
echo "build with CMake and PKG_REAXFF=yes, or refresh the traditional package and rebuild"

