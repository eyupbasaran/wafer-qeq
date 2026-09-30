# QEq contribution review after the strong controls

The preserved work establishes accepted simulator endpoints and useful,
auditable negative controls. It does **not** yet establish a publishable new
solver, a custom full-size speedup, or an economical new certification method.
This review explains which claims survive and what evidence would change that
decision. It is a bounded literature and evidence review, not a new experiment,
an exhaustive novelty search, or a prediction of publication acceptance.

Start with [the claim decisions](CLAIM_REVIEW.md), then the
[primary-source notes](RELATED_WORK.md) and the [next-step decision](NEXT_STEP.md).
The [technical report draft](TECHNICAL_REPORT_DRAFT.md) combines the supported
findings and limitations into a reviewable narrative, not a submission claim.
The accompanying `check_evidence.py` reconstructs selected comparisons from
preserved JSON records and records their byte identities. It does not rerun
the simulator or independently recompute the numerical endpoint audits.

The external literature was checked on 30 September 2026. Primary-source
access is distinguished from search-index excerpts and unavailable full text.
No external paper is redistributed. Existing sources, gates and evidence are
unchanged. Root worked locally; no VM job, agent, physical-WSE execution,
additional resource or new runtime campaign was launched for this review.

## What is worth retaining

The strongest current deliverable is a reproducible technical case study of
how stronger controls change an apparent acceleration claim. Its organizing
question is whether a numerical or operation-count improvement survives an
accepted-solution comparison, implementation feasibility, and complete cost
accounting. This is a useful question for the artifact; its answer is not a
new general theorem, and its publication significance remains unestablished.

The three comparisons must stay separate: native simulator cycles, instrumented
host sequence costs, and incremental host checking costs have different
boundaries. They cannot be combined into a speedup, fitted as interchangeable
cost units, or presented as physical hardware measurements.

## Evidence check

From the workspace root, using an existing Python interpreter:

```text
python -B literature_claim_audit_20260930_v1/check_evidence.py --output NEW_OUTPUT_DIRECTORY
python -B literature_claim_audit_20260930_v1/check_native_and_reuse.py --output ANOTHER_NEW_OUTPUT_DIRECTORY
```

The output directory must not exist. Only standard-library JSON, rational
arithmetic, hashing and descriptive statistics are used. The check reads a
small explicitly named evidence set; it does not scan or replay the full archive.
The generated record states every assertion and its verification limits.

This artifact is a research decision record in the existing repository format,
not a submission, a public release, or a declaration that the research goal has
been achieved. Reopening a stopped experimental route requires a materially
different, prospectively specified question, not a new name for a failed gate.
