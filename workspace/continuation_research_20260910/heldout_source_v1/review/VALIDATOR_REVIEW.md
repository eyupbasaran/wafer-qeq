# Stock MD pilot validation contract

This independent validator reads preserved local evidence only. It imports no
source runner, scientific solver, NumPy or SDK. The parent controls its single
actual saved-capture invocation after reviewing the prepared seal.

The entrypoint is `audit_pilot.py --seal-sha256 <reviewed prepared seal digest>
--output <fresh output directory>`. Its default root is the enclosing
`heldout_source_v1` directory. Output creation is exclusive. This entrypoint
has no subprocess, transport, retry or source-evaluation path.

Custody checks bind the root-reviewed seal to the launcher, remote source,
sampling protocol and exact payload. Original data/force-field/input/license
hashes and stock binary identity are fixed. An independent line-token input
transformation preserves all chemical settings. Successful evidence has exactly
13 files, an authenticated manifest excluding itself, and bit-identical raw-wire
and retrieved contents. Nonregular files and unknown inventory members fail.
Sizes are limited to16 MiB per evidence file,64 MiB decoded total and90 MiB
wire. Source and transport execution receipts are checked separately; an
authenticated failed source process is preserved as a failure disposition.

The state check requires two sorted3000-atom frames at steps0/100 and eleven
thermo records at steps0,10,...,100 followed by the sole completed Loop line.
It checks unchanged IDs/types and fixed periodic box; initial coordinates agree
with the original charge-style data modulo the cell. Initial charge is not
compared because the stock setup QEq updates it. Coordinates slightly outside
the box remain legal. State and thermo values must be finite; temperature,
kinetic energy, density and volume must be positive. Only the known X-valency
warning is allowed. Raw thermo trends and charge summaries are retained.

A pass establishes basic viability of one50 fs stock trajectory. It does not
qualify equilibration, force-field transferability, a heldout QEq operator,
predictor history, a candidate solver or device performance. NVT total energy
and pressure have no artificial conservation or ambient-value acceptance gate.
Sampled output/disk receipts are not hard-quota or true-peak proofs. Local
parsing remains a bounded-input operation, without its own process watchdog.

Synthetic state and custody tests contain no actual atom-state inputs. The
original parser allowed an extra thermo row after step100; the independently
reviewed correction and its negative test are preserved in state-tests-v2.
Input token matching was corrected after preparation encountered the exact
official input's multiple spaces; original source bytes remain unchanged.
All prior synthetic receipts remain preserved.
