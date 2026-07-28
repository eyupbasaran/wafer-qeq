"""Canonical, source-bound explicit candidate portfolios for A2 development.

This module deliberately does not import :mod:`a2_joint_optimizer`.  It owns
only the immutable input model and its canonical encoding so optimizer search
and independent certificate reconstruction can consume the same bound object.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Final

from waferqeq_compiler.ir import MulticastTree

EXPLICIT_CANDIDATE_FAMILY_PREFIX: Final = "explicit-preregistered::"
EXPLICIT_CANDIDATE_PORTFOLIO_SCHEMA: Final = (
    "waferqeq.a2-explicit-candidate-portfolio"
)
EXPLICIT_CANDIDATE_PORTFOLIO_SCHEMA_VERSION: Final = 1

_PORTFOLIO_ID_PATTERN: Final = re.compile(r"[a-z0-9][a-z0-9._-]{0,127}")
_CANDIDATE_ID_PATTERN: Final = re.compile(r"[a-z0-9][a-z0-9._-]{0,95}")
_SOURCE_NAME_PATTERN: Final = re.compile(r"[a-z0-9][a-z0-9._-]{0,127}")
_SHA256_PATTERN: Final = re.compile(r"[0-9a-f]{64}")


def _require_matching_string(
    value: object,
    *,
    field: str,
    pattern: re.Pattern[str],
) -> str:
    if type(value) is not str or pattern.fullmatch(value) is None:
        raise ValueError(f"{field} is not a canonical ASCII identifier")
    return value


def _require_portfolio(
    portfolio: object,
) -> A2ExplicitCandidatePortfolio:
    if type(portfolio) is not A2ExplicitCandidatePortfolio:
        raise TypeError(
            "portfolio must be an A2ExplicitCandidatePortfolio"
        )
    A2ExplicitCandidatePortfolio.__post_init__(portfolio)
    return portfolio


@dataclass(frozen=True, slots=True)
class A2PortfolioSourceBinding:
    """A canonical semantic source name and its lowercase SHA-256 digest."""

    name: str
    sha256: str

    def __post_init__(self) -> None:
        _require_matching_string(
            self.name,
            field="source binding name",
            pattern=_SOURCE_NAME_PATTERN,
        )
        _require_matching_string(
            self.sha256,
            field="source binding sha256",
            pattern=_SHA256_PATTERN,
        )


def family_for_candidate_id(candidate_id: str) -> str:
    """Return the unique optimizer family label for a canonical candidate ID."""

    canonical_id = _require_matching_string(
        candidate_id,
        field="candidate_id",
        pattern=_CANDIDATE_ID_PATTERN,
    )
    return f"{EXPLICIT_CANDIDATE_FAMILY_PREFIX}{canonical_id}"


def candidate_id_from_explicit_family(family: object) -> str | None:
    """Parse a syntactically valid explicit family, otherwise return ``None``."""

    if type(family) is not str or not family.startswith(
        EXPLICIT_CANDIDATE_FAMILY_PREFIX
    ):
        return None
    candidate_id = family.removeprefix(EXPLICIT_CANDIDATE_FAMILY_PREFIX)
    if _CANDIDATE_ID_PATTERN.fullmatch(candidate_id) is None:
        return None
    if family_for_candidate_id(candidate_id) != family:
        return None
    return candidate_id


def is_explicit_candidate_family(family: object) -> bool:
    """Return whether ``family`` is a canonical explicit-family label."""

    return candidate_id_from_explicit_family(family) is not None


@dataclass(frozen=True, slots=True)
class A2ExplicitTreeCandidateSpec:
    """One preregistered multicast tree with a stable candidate identity."""

    candidate_id: str
    tree: MulticastTree

    def __post_init__(self) -> None:
        family_for_candidate_id(self.candidate_id)
        if type(self.tree) is not MulticastTree:
            raise TypeError("tree must be a MulticastTree")
        MulticastTree.__post_init__(self.tree)

    @property
    def family(self) -> str:
        return family_for_candidate_id(self.candidate_id)


def _entry_sort_key(
    entry: A2ExplicitTreeCandidateSpec,
) -> tuple[int, str]:
    return (entry.tree.value_id, entry.candidate_id)


def _source_sort_key(
    binding: A2PortfolioSourceBinding,
) -> tuple[str, str]:
    return (binding.name, binding.sha256)


@dataclass(frozen=True, slots=True)
class A2ExplicitCandidatePortfolio:
    """A nonempty, canonical tuple of source-bound explicit candidates."""

    portfolio_id: str
    workload_sha256: str
    entries: tuple[A2ExplicitTreeCandidateSpec, ...]
    source_bindings: tuple[A2PortfolioSourceBinding, ...]

    def __post_init__(self) -> None:
        _require_matching_string(
            self.portfolio_id,
            field="portfolio_id",
            pattern=_PORTFOLIO_ID_PATTERN,
        )
        _require_matching_string(
            self.workload_sha256,
            field="workload_sha256",
            pattern=_SHA256_PATTERN,
        )
        if type(self.entries) is not tuple or not self.entries:
            raise ValueError("entries must be a nonempty tuple")
        if not all(
            type(entry) is A2ExplicitTreeCandidateSpec
            for entry in self.entries
        ):
            raise TypeError(
                "entries must contain only A2ExplicitTreeCandidateSpec"
            )
        for entry in self.entries:
            A2ExplicitTreeCandidateSpec.__post_init__(entry)
        if self.entries != tuple(sorted(self.entries, key=_entry_sort_key)):
            raise ValueError(
                "entries must be canonically sorted by "
                "(tree.value_id, candidate_id)"
            )
        candidate_ids = tuple(entry.candidate_id for entry in self.entries)
        if len(set(candidate_ids)) != len(candidate_ids):
            raise ValueError("candidate IDs must be globally unique")
        value_trees = tuple(
            (entry.tree.value_id, entry.tree) for entry in self.entries
        )
        if len(set(value_trees)) != len(value_trees):
            raise ValueError(
                "a value/tree pair may appear only once in a portfolio"
            )

        if (
            type(self.source_bindings) is not tuple
            or not self.source_bindings
        ):
            raise ValueError("source_bindings must be a nonempty tuple")
        if not all(
            type(binding) is A2PortfolioSourceBinding
            for binding in self.source_bindings
        ):
            raise TypeError(
                "source_bindings must contain only "
                "A2PortfolioSourceBinding"
            )
        for binding in self.source_bindings:
            A2PortfolioSourceBinding.__post_init__(binding)
        if self.source_bindings != tuple(
            sorted(self.source_bindings, key=_source_sort_key)
        ):
            raise ValueError(
                "source_bindings must be canonically sorted by (name, sha256)"
            )
        source_names = tuple(
            binding.name for binding in self.source_bindings
        )
        if len(set(source_names)) != len(source_names):
            raise ValueError("source binding names must be unique")


def explicit_candidate_for_family(
    portfolio: A2ExplicitCandidatePortfolio,
    family: object,
) -> A2ExplicitTreeCandidateSpec | None:
    """Return the exact registered spec for ``family``, if one exists."""

    checked_portfolio = _require_portfolio(portfolio)
    candidate_id = candidate_id_from_explicit_family(family)
    if candidate_id is None:
        return None
    for entry in checked_portfolio.entries:
        if entry.candidate_id == candidate_id:
            return entry
    return None


def explicit_family_is_registered(
    portfolio: A2ExplicitCandidatePortfolio,
    family: object,
) -> bool:
    """Return whether ``family`` belongs to this exact retained portfolio."""

    return explicit_candidate_for_family(portfolio, family) is not None


def explicit_candidate_families(
    portfolio: A2ExplicitCandidatePortfolio,
) -> tuple[str, ...]:
    """Return the portfolio's canonical explicit-family sequence."""

    checked_portfolio = _require_portfolio(portfolio)
    return tuple(entry.family for entry in checked_portfolio.entries)


def _tree_record(tree: MulticastTree) -> dict[str, object]:
    return {
        "edges": [list(edge) for edge in tree.edges],
        "root_pe": tree.root_pe,
        "terminal_pes": list(tree.terminal_pes),
        "value_id": tree.value_id,
    }


def explicit_candidate_portfolio_record(
    portfolio: A2ExplicitCandidatePortfolio,
) -> dict[str, object]:
    """Return the complete canonical record hashed by this module."""

    checked_portfolio = _require_portfolio(portfolio)
    return {
        "entries": [
            {
                "candidate_id": entry.candidate_id,
                "family": entry.family,
                "tree": _tree_record(entry.tree),
            }
            for entry in checked_portfolio.entries
        ],
        "portfolio_id": checked_portfolio.portfolio_id,
        "schema": EXPLICIT_CANDIDATE_PORTFOLIO_SCHEMA,
        "schema_version": EXPLICIT_CANDIDATE_PORTFOLIO_SCHEMA_VERSION,
        "source_bindings": [
            {
                "name": binding.name,
                "sha256": binding.sha256,
            }
            for binding in checked_portfolio.source_bindings
        ],
        "workload_sha256": checked_portfolio.workload_sha256,
    }


def explicit_candidate_portfolio_sha256(
    portfolio: A2ExplicitCandidatePortfolio,
) -> str:
    """Return SHA-256 over canonical JSON of the complete portfolio record."""

    payload = json.dumps(
        explicit_candidate_portfolio_record(portfolio),
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


__all__ = [
    "A2ExplicitCandidatePortfolio",
    "A2ExplicitTreeCandidateSpec",
    "A2PortfolioSourceBinding",
    "EXPLICIT_CANDIDATE_FAMILY_PREFIX",
    "EXPLICIT_CANDIDATE_PORTFOLIO_SCHEMA",
    "EXPLICIT_CANDIDATE_PORTFOLIO_SCHEMA_VERSION",
    "candidate_id_from_explicit_family",
    "explicit_candidate_families",
    "explicit_candidate_for_family",
    "explicit_candidate_portfolio_record",
    "explicit_candidate_portfolio_sha256",
    "explicit_family_is_registered",
    "family_for_candidate_id",
    "is_explicit_candidate_family",
]
