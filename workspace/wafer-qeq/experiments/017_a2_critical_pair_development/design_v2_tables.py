"""Literal mixed-level row tables for Experiment 017 design v2.

The tables contain level indices in ``TABLE_FIELDS`` order.  They were frozen
after deterministic, in-memory coverage searches and are always re-audited by
``design_v2`` before any case plan is returned.  They contain no case outcomes.
"""

from __future__ import annotations


TABLE_FIELDS = (
    "value_count",
    "background_load",
    "mesh",
    "incumbent_family",
    "payload_words",
    "remote_terminals_per_value",
    "resource_pressure",
    "source_terminal_span",
)

# Budget-calibration table.  It is deliberately not represented as a
# strength-2 orthogonal array: twelve rows cannot fully balance all mixed-level
# projections under the structural value/background constraint.  Its exact
# coverage floors are enforced by design_v2.
CALIBRATION_INDEX_ROWS = (
    (2, 2, 0, 0, 2, 1, 2, 2),
    (1, 0, 0, 3, 1, 2, 2, 0),
    (1, 1, 3, 0, 0, 0, 2, 1),
    (0, 0, 1, 0, 2, 0, 1, 0),
    (2, 0, 2, 1, 2, 2, 1, 1),
    (2, 2, 1, 3, 1, 0, 0, 1),
    (1, 2, 2, 1, 0, 1, 0, 0),
    (2, 1, 3, 2, 1, 1, 1, 0),
    (0, 0, 0, 2, 0, 1, 0, 1),
    (0, 0, 3, 3, 0, 2, 1, 2),
    (1, 1, 1, 2, 2, 2, 0, 2),
    (0, 0, 2, 1, 1, 0, 2, 2),
)

# Scientific oracle table.  Every supported pair cell is represented.
ORACLE_INDEX_ROWS = (
    (0, 0, 1, 3, 1, 1, 0, 1),
    (1, 0, 2, 3, 1, 2, 2, 1),
    (2, 0, 1, 2, 2, 2, 1, 2),
    (0, 0, 1, 3, 0, 0, 0, 2),
    (1, 0, 0, 0, 0, 0, 0, 0),
    (2, 0, 3, 1, 0, 1, 2, 0),
    (0, 0, 0, 2, 1, 1, 2, 2),
    (1, 1, 1, 2, 0, 1, 1, 0),
    (2, 1, 2, 1, 2, 1, 0, 2),
    (0, 0, 2, 1, 1, 0, 1, 0),
    (1, 1, 1, 1, 2, 0, 2, 1),
    (2, 1, 0, 3, 0, 2, 2, 0),
    (0, 0, 3, 0, 2, 0, 2, 2),
    (1, 1, 3, 0, 1, 2, 1, 2),
    (2, 1, 3, 2, 1, 0, 0, 1),
    (0, 0, 0, 0, 2, 1, 1, 1),
    (1, 2, 2, 2, 0, 0, 2, 2),
    (2, 2, 1, 0, 1, 2, 2, 0),
    (0, 0, 2, 2, 2, 2, 0, 0),
    (1, 2, 3, 3, 2, 1, 0, 0),
    (2, 2, 2, 0, 0, 1, 1, 1),
    (0, 0, 3, 1, 0, 2, 1, 1),
    (1, 2, 0, 1, 1, 2, 0, 2),
    (2, 2, 0, 3, 2, 0, 1, 1),
)

# Cost/memory scale table.  It has full pair support and bounds every
# contingency cell to at most one count outside product-marginal floor/ceil.
SCALE_INDEX_ROWS = (
    (2, 1, 3, 3, 2, 0, 0, 1),
    (0, 0, 0, 0, 1, 0, 0, 0),
    (3, 2, 1, 0, 0, 1, 0, 1),
    (2, 2, 0, 2, 2, 1, 2, 2),
    (3, 1, 1, 3, 2, 2, 2, 0),
    (0, 2, 0, 1, 2, 1, 1, 0),
    (1, 0, 2, 2, 1, 2, 2, 0),
    (3, 1, 1, 2, 1, 0, 1, 2),
    (2, 2, 2, 3, 1, 2, 0, 2),
    (1, 0, 1, 2, 2, 1, 0, 1),
    (0, 2, 1, 1, 1, 2, 2, 1),
    (2, 1, 2, 0, 0, 1, 2, 0),
    (1, 1, 3, 1, 1, 1, 1, 0),
    (1, 2, 3, 0, 1, 0, 2, 2),
    (0, 1, 2, 0, 2, 2, 1, 2),
    (1, 1, 0, 1, 0, 2, 0, 2),
    (3, 0, 2, 1, 2, 0, 0, 2),
    (0, 0, 3, 3, 0, 1, 2, 2),
    (3, 0, 0, 3, 1, 1, 1, 1),
    (1, 2, 2, 3, 0, 0, 1, 1),
    (2, 0, 3, 0, 2, 2, 1, 1),
    (3, 2, 3, 2, 0, 2, 0, 0),
    (2, 0, 1, 1, 0, 0, 1, 0),
    (0, 1, 0, 2, 0, 0, 2, 1),
)
