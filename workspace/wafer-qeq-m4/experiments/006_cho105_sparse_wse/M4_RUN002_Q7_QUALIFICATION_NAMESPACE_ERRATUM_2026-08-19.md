# M4 run-002 Q7 qualification-namespace erratum (2026-08-19)

## Status and scope

This append-only erratum corrects two attempt-specific path expectations found
after G11 was committed and before any Q7 qualification was created. The G11
activation gate still required the Q4 attempt-007 contained-home control path
and host machine-identity evidence path. A fresh Q7 attempt-008 qualification
therefore could not satisfy the committed gate without reusing stale namespace
names.

This correction changes governance and compiler-free evidence naming only. It
does not alter the M4 scientific source, dataset, P/S arms, process order,
endpoints, correctness checks, thresholds, runner behavior, compile command,
retained-timing protocol, or physical-WSE prohibition. It grants no retry,
compile, materialization, simulator/runtime, timing, outcome-access, claim, or
physical-WSE authority.

## Canonical namespace contract

Q4-v7 carries an exact `qualification_namespace` object inside its
`qualification` ledger:

```json
{"attempt":8,"series":"q7"}
```

The key set is exact. `series` is exactly `q7`; `attempt` is an integer, not a
Boolean, in the inclusive range 8 through 999. The gate uses the first 12
hexadecimal characters of the Q4-v7 source governance commit and the attempt
formatted as exactly three zero-padded decimal digits. It derives, rather than
trusts, these exact values:

- evidence root:
  `results/m4-run002-q7-preactivation-<governance-prefix12>-attempt-<NNN>`;
- host machine-identity record:
  `<evidence-root>/records/host-machine-identity.json`;
- contained-home control path:
  `/home/ubuntu/waferqeq-q7-unbound-control-<governance-prefix12>-attempt-<NNN>.txt`;
- contained-home control payload:
  `waferqeq-q7-unbound-control-<governance-prefix12>` followed by one LF.

The gate rejects missing or additional namespace keys, a different series,
Boolean or non-integer attempts, attempts outside the frozen range, stale
attempt suffixes, governance-prefix mismatches, and cross-record path or
payload mismatches. A later fresh compiler-free qualification attempt may use
the same G12 governance bytes with a new in-range attempt number. That is only
fresh evidence collection; it does not authorize an execution retry or relax
the one-shot campaign rules.

## Forward-only topology and custody

The correction is forward-only:

1. G11 remains the immutable nine-path activation-receipt provenance repair.
2. G12 adds this erratum and modifies only the gate, wrapper, and their two
   existing regression suites.
3. Q7 is a one-file child of G12 containing the fresh Q4-v7 qualification.
4. A2 is a one-file child of Q7 activating the repair receipt.

Q4-v7 binds this erratum as a source input. The wrapper authenticates and
retains it with the other governance inputs, validates the exact five-path G12
diff and the preserved nine-path G11 diff, and preserves all earlier custody.
The focused compiler-free suite remains exactly 26 modules and 583 passing
tests; the existing gate and wrapper regression nodes are strengthened without
adding a test module or changing scientific coverage.
