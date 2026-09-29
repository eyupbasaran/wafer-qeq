# Root source and audit gate

10 September 2026, approximately10:34UTC. The user requested continued
experiments. Root read the old/new plan, numerical core/model, driver diff,
independent trace/model, actual auditor and both bounded wrappers. The only
driver changes are frozen-input path, new12:00UTC cutoff and180s aggregate cap.
Core and numerical model are byte-identical to the reviewed deferred versions.

Frozen actual sources:
- core:d8b43c4e6d767c1c33ce14914249af48cf211661099a6fc789079da54e0233e3
- model:6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452
- driver:be2b810317a0880d6ffbe6fb53e3cea574d07343b72c7d45da9866b88a8bb945
- source wrapper:f200ed5b908e8ffb7c2b297a7d09478b860e5e275f2f88670bc52ea208cb4b5a
- actual auditor:e30067adb5c5b8e8b7c253c8cc6ec984c694a80f417c22e03745bfcd4c330b23
- audit wrapper:37abbed912174c3e7cb61ddbc0da5b202c250cbde8bc7d5657fbbcb5b7454da0
- plan:00791c2e1b4037185b3406159e4d96e847a3598d0388cf67fa0db1735acb58b1
- ledger:a5cc0a9f2838d15e6d2b3edb600503be7a36afdc1d112578daafc0f2dc4b4179

Six driver fake groups, eleven independent audit groups, fourteen wrapper groups
and three final-pin wrapper groups passed. Wrapper tests used exactly one live
sleep/print child for Windows process sampling, with no scientific input. The
initial bundled-Python import failure is recorded separately and charged.
Unchanged numerical-core tests are reused from preserved evidence rather than
rerunning source controls. The new numerical trace tests use synthetic data only.

Conservative cumulative CPU and active-wall prior, each28seconds:
20 preparation/final-evidence allocation +1 failed import +1 environment check
+1 driver tests +3 independent audit tests +2 wrapper tests. This dominates all
reported complete process/test receipts. Each actual wrapper adds its own1s
terminal-record charge; do not charge that tail twice. The source child cap is
30s and audit child cap60s within180 total. No actual source/audit run occurred
before this review. Root will use exclusive `run-v1` and `audit-v1` outputs.

The audit is conditional on complete candidate/cap evidence from the sole source
operation. Numerical breakdown stops without fabricating complete history.
Root will bind the actual source receipt hash and cumulative totals before audit.
No new reference factorization, historical control rerun, SSH or simulator action.
