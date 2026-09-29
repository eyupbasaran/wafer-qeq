# Experiment 009 local validation record

Recorded on 2026-07-20 after extracting the compact evidence archive on the
local Windows workspace. This record is evidence about validation and archive
integrity; it is not a new solver measurement.

## Strict result validation

Executed from `experiments/009_cg_bicgstab_spd_scaling`:

```text
python validate_results.py \
  --results-dir final-scaling-results-13.60.206.210-20260720/results \
  --cases cases.tsv \
  --input-contract input_contract.json \
  --solver-summary final-scaling-results-13.60.206.210-20260720/results/solver_summary.csv \
  --solver-markdown final-scaling-results-13.60.206.210-20260720/results/solver_summary.md \
  --paired-summary final-scaling-results-13.60.206.210-20260720/results/paired_summary.csv \
  --paired-markdown final-scaling-results-13.60.206.210-20260720/results/paired_summary.md
```

Result:

```text
Validated 8 successful solver records: exactly one matched CG/BiCGStab pair for each z in {4,8,16,32}.
fixed_4x6_z4: N=96, iterations(CG/BiCGStab)=9/6, cycles(CG/BiCGStab)=47561/61970, CG/BiCGStab=0.767484
fixed_4x6_z8: N=192, iterations(CG/BiCGStab)=9/6, cycles(CG/BiCGStab)=59180/77222, CG/BiCGStab=0.766362
fixed_4x6_z16: N=384, iterations(CG/BiCGStab)=10/6, cycles(CG/BiCGStab)=90811/107723, CG/BiCGStab=0.843005
fixed_4x6_z32: N=768, iterations(CG/BiCGStab)=10/6, cycles(CG/BiCGStab)=141961/168726, CG/BiCGStab=0.841370
```

## Compact archive integrity

Local SHA-256 recomputation:

```text
81d3578dbf6f93e7241c74d4c22d2c160456afa02f15ca8141a2303624c8972a
```

File:
`009-cg-bicgstab-spd-scaling-evidence-20260720T135025Z.tar.gz`

This matches the hash recorded when the compact archive was created on the
remote host. The archive intentionally excludes the multi-GiB raw `stream0`
traces; those remain intact on the remote machine.

## Portable report verification

`verification_receipt.json` records successful canonical validation, static
chart extraction, packaging, source-dialog interaction, and responsive browser
checks at 1440 px and 390 px. The generated report contains one chart, two
tables, and fifteen report blocks.
