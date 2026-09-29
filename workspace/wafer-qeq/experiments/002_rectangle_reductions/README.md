# Experiment 002: rectangle-wide fused reductions

## Research question

How much simulator-cycle cost can be removed by combining the scalar products
and charge reductions of two independent PCG recurrences?

## Baselines

1. Two fully independent PCG solves and reductions.
2. Shared matrix application with independent reductions.
3. Shared matrix application with packed/fused reductions.

The full-rectangle row-reduce, column-reduce, and broadcast topology from the
official SDK examples is the starting baseline. Any copied or adapted source
must retain its license and notices.

