# WaferQEq A2 critical-pair development design v2 amendment

Status: design metadata frozen; no scientific workload has been executed.

## Why v1 is rejected

`A2-CP-DEV-v1` remains preserved as an audit record but is rejected before
execution. Its proposed nonfocal-background treatment contains 10 of 48
`dev-cal-v1` rows and 48 of 192 `dev-oracle-v1-base` rows with two total
values and a nonzero background. Those rows cannot contain two focal values
plus the proposed background. The v1 axis table also fails the preregistered
pairwise-support gate, so it cannot support clean axis-effect interpretation.

No v1 workloads, optimizer runs, oracle labels, simulator runs, device runs,
or scientific outcomes were produced.

## Frozen v2 scope

The v2 design uses new identifiers and namespaces; it does not rewrite v1.

| Namespace | Role | Cases |
| --- | --- | ---: |
| `dev-cal-v2` | budget calibration only | 96 |
| `dev-oracle-v2` | 192 bases plus 192 metamorphic children | 384 |
| `dev-scale-v2` | scaling development | 192 |
| **Total** | pre-execution case plans | **672** |

Every row reserves exactly two focal values and derives
`background_value_count = value_count - 2`. Consequently, `value_count=2`
forces zero background; the reverse implication is intentionally not
asserted. The literal tables enforce the registered structural combinations
and deterministic counterbalancing.

Calibration has a narrower claim boundary: it may select budgets, but it may
not be used for axis-effect inference. Its pairwise support floors are 10 for
ordinary 4-by-4 pairs, 9 for 4-by-3 pairs, 8 for ordinary 3-by-3 pairs, and 7
for the structurally constrained `value_count` by `background_load` pair.
Oracle and scale tables cover every feasible pairwise cell, with maximum
product-marginal floor/ceiling deviation of one. These gates establish design
adequacy; they do not claim that the literal tables are globally optimal.

## Content-addressed freeze

- Manifest SHA-256:
  `5345dc3859a8db3241beac41037604fc758f97819c260760502842b957c84f29`
- Complete case-set SHA-256:
  `2b320d2546817b34b6b939ebccf787df3b7db4c59b675a0bce5317639e517990`
- Literal-table SHA-256 (`dev-cal-v2`):
  `202f25745ec464039113713f1b222168eb596c1e6b8c264c2590138e3b0e9a3b`
- Literal-table SHA-256 (`dev-oracle-v2`):
  `8e5f1ff4bf28873fe678b2f8af42a9b8a812709609f5f727de71eccfe61828f8`
- Literal-table SHA-256 (`dev-scale-v2`):
  `7e90891a87592e02783e00500111485ea0bef1a5605ca0d05e6e236e665007a6`
- Balance-audit SHA-256 (`dev-cal-v2`):
  `d51fc5d4a6799016c8244ed31095dc3a3002be7ceb4ed7913b1228b43ea595c2`
- Balance-audit SHA-256 (`dev-oracle-v2`):
  `385b1d56adf037d199860d4db7ac89b2e726f208632a215915ca9a36a0d1de7b`
- Balance-audit SHA-256 (`dev-scale-v2`):
  `a427b853a18520d415fc4124530989ad78cf4b6439aa6260419eaa8294d2ef20`

The manifest binds the literal tables, balance audits, feasibility contract,
treatment registry, v1 rejection record, and claim boundaries. Tests assert
the frozen hashes so an intentional design amendment is required to change
content.

## Execution boundary and next stage

This amendment creates metadata only. It does not create workloads, compute
optimizer or oracle labels, open validation or held-out data, invoke the
Fabric Simulator or a WSE device, or write result artifacts. The immediate
next stage is a separately reviewed constructor that materializes workloads
from these exact case plans and fails closed on any hash or feasibility
mismatch.
