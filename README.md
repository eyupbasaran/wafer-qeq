# WaferQEq private G0 source baseline

This repository is the private, pre-outcome source baseline for the WaferQEq
Experiment 017 compiler study. It freezes reviewed source, tests, an
outcome-blind execution plan, and source-custody controls before any causal
outcome, Fabric Simulator result, or physical WSE-3 result is admitted.

The corrected baseline is `private-g0-source-v2`. The immutable
`private-g0-source-v1` tag is retained as a failed candidate: its byte controls
were valid for its tree, but a fresh Linux clone exposed two missing historical
lineage files, two stale privacy assertions, and an omitted self-audit toolchain.
The v1 tag must not be moved, deleted, or used as an execution baseline.

## What this baseline establishes

- The functional source union is exactly 85 files: 66 causal-runner files,
  14 Phase-3 files, and five sealed-portfolio files.
- Every other reviewed file is in one complete, disjoint nonfunctional support
  closure.
- The retained protocol, protocol-verification receipt, sanitized disclosure,
  and masked preflight are deterministic outcome-free inputs, not scientific
  outcomes.
- The source tree contains its auditor, control builder, boundary verifier,
  focused custody tests, byte-preserved v1 lineage sources, package markers,
  validation lock, and canonical Linux runner plan.
- The approved staging policy is private and source-only. It is not public
  release clearance or a legal opinion.

The exact controls are the [allowlist](provenance/g0/experiment017-source-staging-allowlist-v1.txt),
[required closures](provenance/g0/experiment017-required-closures-v1.json), and
[approved policy](provenance/g0/experiment017-source-staging-policy-v1.json).
The exact outcome-free planning evidence is the
[canonical Linux runner plan](provenance/g0/experiment017-causal-runner-plan-v2-linux.json).
The sealed pre-outcome portfolio has its own
[scope statement](evidence/experiment017-primary-sham-portfolio-20260727/README.md).

## Nonclaims

This baseline does not establish chemistry relevance, compiler execution,
CSL generation or compilation, device legality, Fabric Simulator behavior,
physical WSE-3 behavior, scientific throughput, or a causal scientific result.
No production outcome package, external anchor, raw diagnostic tree, or causal
outcome shard belongs in this source baseline.

## Canonical Linux verification

Use Git and CPython 3.12.3 on x86_64 Linux; this is the exact runtime identity
recorded in the retained plan. Exact validation package versions are frozen in
[`requirements/linux-py312-runtime-constraints.txt`](requirements/linux-py312-runtime-constraints.txt),
and the complete installation graph is hash-locked in
[`requirements/linux-py312-dev-formal.txt`](requirements/linux-py312-dev-formal.txt).
Dependency installation and package-index access are separate provisioning
steps; the source audit itself uses only Python's standard library and Git.

```bash
python -m pip install --require-hashes \
  -r requirements/linux-py312-dev-formal.txt

export BLIS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export PYTHONHASHSEED=0
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=src:.

python -B -m tools.audit_git_staging_allowlist_v1 \
  --repository . --mode prestage
python -B -m tools.audit_git_staging_allowlist_v1 \
  --repository . --mode index
python -B -m pytest -q -p no:cacheprovider \
  tests/test_experiment017_g0_source_controls_v1.py \
  tests/test_git_staging_allowlist_v1.py \
  tests/test_experiment017_source_release_boundary_v1.py
python -B -m pytest -q -p no:cacheprovider
```

Both audits must pass. The full suite must finish with zero failures, errors,
or skips, and `git status --porcelain` must remain empty. The canonical module
form (`python -m ...`) is the supported custody-tool interface.

The source inventory is intentionally not a fourth self-referential control.
The auditor reconstructs its exact canonical bytes from the policy,
classification partition, and required-closure manifest. The retained runner
plan is included because it cannot be reconstructed from those controls alone.

## Next gate

After this private G0 tree passes from a brand-new Linux clone, the next work is
simulator-side CSL compilation and execution qualification. A professor or
physical WSE-3 allocation is not required for this source-custody gate. Real
WSE-3 access becomes necessary only when the simulator, legality, numerical,
and measurement gates are complete and hardware validation is the next
remaining claim.
