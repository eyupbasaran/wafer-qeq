# Experiment 000: FP64 oracle and fused-PCG baseline

## Goal

Establish the mathematical and numerical contract before implementing CSL.

## Run

From the repository root:

```bash
python -m pytest
python run_reference.py --atoms 32 --frames 8
```

## Pass conditions

- Independent dense KKT and direct dual solutions agree.
- Fused two-RHS PCG agrees with the KKT oracle.
- Charge conservation, stationarity, invariance, and failure tests pass.
- Warm-start solutions converge to the same oracle result.

The generated alternating-chain trajectory is a numerical fixture, not a
chemical validation dataset.
