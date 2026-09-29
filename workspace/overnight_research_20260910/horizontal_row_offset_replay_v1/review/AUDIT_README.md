# Independent actual audit

The auditor is prepared and its 14 offline synthetic tests passed. These tests do not execute a simulator or read actual returned evidence.

After the parent confirms capture completion, execute once with the package identity already recorded at launch:

```
python -B review/audit_replay.py --package-sha256 DECLARED_SHA256 --package-bytes DECLARED_BYTES --output review/actual-audit-v1
```

The output directory must not exist. The package pin is an explicit predeclared argument; the auditor never derives the expected identity from returned evidence. It independently verifies the five source pins, package, local launch intent, returned archive, extracted files, preserved inventory and raw-array receipts. It does not import the simulator driver.

Per arm, it checks all 728 completed output words and eight configuration-echo words. The new 192 scratch-history words cover the source prefix and untouched tail for every coach, plus the unused receiver's poison history. QEQFR records are checked in per-PE order against expected coach/stage fields and raw transition readbacks. Cross-PE global log ordering is not interpreted.

The report includes each arm's first differences and mode-to-mode comparisons with only the declared status mode fields normalized. Same-binary original-offset corruption followed by an exact scratch arm supports this intervention, without proving alignment restrictions or the full native kernel's correctness. Missing evidence or any protocol, content, custody or log discrepancy cannot become a passing arm.
