# Current contribution decision

**Continue as a numerical software-verification case study, but do not yet
claim a publishable full paper.** The finding now concerns an external,
maintained library contract rather than a self-selected FP32 acceptance rule.
Official API calls, exact one-sided witnesses, native PME readback and a
prospective size-boundary prediction support a real correctness result.

The evidence goes beyond an unexplained failing example: it predicts a failure
region, exposes a second gauge-sensitive CG case, separates main and secondary
stopping gates and tests isolated causal interventions. These features make a
technical report or software-verification case study plausible. Whether they
meet a particular venue's novelty and usefulness standard requires external
review; packaging or the number of saved files does not settle that question.

| Supported now | Not established |
|---|---|
| Reference default stopping tolerance can be violated | Failure rate in realistic workloads |
| Two-target identical-charge witness proves at least one false acceptance | Which endpoint fails without a separate residual evaluation |
| Registered size boundary predicts the selected held-out sizes | General prediction across chemistry, geometries or platforms |
| Warm CG also fails under the tested common potential shifts | Universal remedy by disabling preconditioning |
| Three of four numerical replays qualify; one miss is retained | Bitwise official solver trace or complete gauge causal closure |
| One-step projected-alpha controls remove four diagnostic residuals | Safe full-solver repair, all-platform regression or MD stability |
| Exact arithmetic reconciles every saved gradient classification | Formal proof of PME derivative arithmetic or exact electrostatics |
| All named new study files restore and hash correctly | External fresh-machine reproduction |

The most valuable next independent result is execution of the small public API
witness on another authorized machine and a maintainer review of the contract
and safe termination policy. A production repair and a predeclared application
observable come after that. The current Windows application-control failures
must not be bypassed. No such future experiment, public issue or longer window
is authorized by this decision document.

See the [technical note](evidence/openmm_followup_synthesis_20261002_v1/TECHNICAL_NOTE.md),
[critical checklist](evidence/openmm_followup_synthesis_20261002_v1/REVIEW_CHECKLIST.md)
and [restoration scope](RESTORATION_AUDIT.json). The original QEq no-speedup and
failed application-need conclusions remain unchanged.
