# Saved host FP32 recurrence replay

This additive study closes one explicit E1/E2 audit gap: all saved host
recurrence transitions and H products in repetition zero are bitwise replayed
by a new implementation. Start with [the result](RESULT.md), then the
[protocol](PROTOCOL.md), [implementation](replay.py), and
[population reconciliation](reconcile.py).

No real solver is rerun. This is not native simulation, a new performance
result, an external replication, or a publication-ready method. Earlier
negative timing and native-fit evidence is preserved without reinterpretation.

## Dependencies and original command

The arithmetic audit uses Python 3.11, NumPy and SciPy already installed in the
research environment; no SDK or credentials. It reads the original E1/E2
archives at workspace-relative paths. The separate reconciliation uses only
the standard library. The synthetic suite uses the pinned original core only
on explicitly synthetic small matrices.

The historical one-shot command was:

```text
python -B host_recurrence_replay_20260930_v1/supervise.py --capture NEW_CAPTURE --output NEW_RESULT
```

The campaign wrapper requires the frozen source and a launch before
2026-09-30 04:15 UTC to preserve the authorized 05:00 UTC closure window. It is
not an unrestricted future experiment launcher. Later reproductions need a
separately authorized run wrapper; the pure `replay_trace` and `product`
functions carry no date-dependent arithmetic. Do not remove a historical
deadline in place or overwrite frozen evidence.

The result includes byte identities for 1,638 source files. Original fixture
redistribution permissions remain unresolved; this package stays in the
existing private repository. This directory does not duplicate the large
original arrays, which remain available under their identified workspace paths.
