# Publication route screen and next research question

Checked against official sources on 29 September 2026. This is a limited venue
and claim-scope review, not an exhaustive novelty search or an acceptance
prediction. A private technical report can preserve the work, but changing its
label does not establish a publishable research contribution.

## A software paper is not an immediate shortcut

The current JOSS submission rules require openly accessible source, an
appropriate open-source license, mature research software, demonstrated research
use and sustained public development. The screening rules explicitly require
more than six months of public repository history. They also require disclosure
of AI assistance and human review and responsibility for assisted outputs.
These are submission conditions, not guarantees of acceptance.
[JOSS official submission rules](https://joss.readthedocs.io/en/latest/submitting.html).

Our inference: the present private evidence catalog is not immediately ready
for that route. Private archival completeness does not establish public-history,
licensing, installability, outside use, or human review requirements. Do not make
the repository public, contact a journal or submit anything as part of this
overnight task. Dataset redistribution and third-party rights remain unresolved.

## A self audit is not an independent replication paper

ReScience C requires replication evidence or documented failure to replicate
existing work, public code and data, and successful independent reproduction by
reviewers. It explicitly excludes replication of an author's own or close
collaborators' research. Its negative-result scope is failed replication, not
any unsuccessful engineering attempt.
[ReScience C official criteria](https://rescience.github.io/write/).

Our inference: these compiler failures and controls on our own implementation
cannot simply be relabeled as a ReScience replication submission. A genuinely
independent external replication would be a different project.

## Avoid borrowing a molecular dynamics performance claim

The Cerebras molecular-dynamics paper examined here reports an Embedded Atom
Method workload and physical-system performance. That is not a matched QEq
baseline for this simulator study, and its acceleration cannot be transferred
to our result. [Santos et al, 2024, abstract and problem overview](https://arxiv.org/html/2405.07898v1).

This single source does not establish that wafer-scale QEq is novel. No claim
that we are first, state of the art, or competitive with a physical MD system
is admitted by this screen.

## The narrow useful artifact

A candid technical case study can currently explain three decision failures:
counting fewer H products without all factor costs; presenting a selective
policy against accurate-only controls when ordinary arithmetic nearly ties it;
and confusing source or data-size reductions with a complete-image fit.
These lessons are supported by this archive, but their novelty, generality
and publication significance remain unestablished.

The next local task should assemble a falsifiable claim-to-evidence matrix and
an executable reader of the accepted endpoint and cost records. Keep failures,
measurement exclusions and development-data exposure visible. A useful artifact
would let an independent reader reconstruct the supported comparisons without
the SDK or credentials; it must not imply that reading a summary replays the
solver or reproduces all native numerical operations.

Before pitching a research paper, one still needs a specific original claim,
an independent system or trajectory test of its mechanism, suitable strong
controls, and qualified complete costs. The existing full-size accepted solve
is valuable implementation evidence, not a speedup demonstration. Ordinary
CHO105 qualification weakens the selective-performance argument rather than
strengthening it. These gaps do not disappear after polishing a manuscript.
