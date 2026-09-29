# A2 two-value audit addendum

This addendum records verification completed after
`A2_TWO_VALUE_EXACT_NEIGHBORHOOD_ORACLE_2026-07-26.md` was written.

Independent adversarial coverage added eight tests for:

- omitted production pair candidates;
- production candidate-generator common-mode mutation;
- width-one/width-two option substitution;
- an exact solve-cap prefix and a forged local-optimum terminal reason;
- reversed pair identity;
- false all-pair result and certificate claims;
- lazy first-yield behavior in both identity streams; and
- pair result/certificate hash stability across `PYTHONHASHSEED=0` and
  `PYTHONHASHSEED=982451653`.

Final verification snapshot:

- focused core, witness, streaming, and independent red-team suite:
  47 passed;
- complete A2 test family: 218 passed;
- full acquired worktree: 975 passed, 7 Windows symlink-capability skips;
- repository-wide Ruff: passed.

Independent red-team test SHA-256:

```text
27f188294cf0165fab1db01b8ab85b2742307c75f32a5140ac245b345d57d56b
```

The seven skips are capability skips for symlink creation on the current
Windows host, not A2 failures.

The result remains a synthetic development result.  It is not activated
protocol evidence and does not establish CSL compilation, Fabric Simulator
execution, WSE-3 legality, cycle performance, chemistry accuracy, all-pair
tree locality, all-tree locality, or global joint optimality.
