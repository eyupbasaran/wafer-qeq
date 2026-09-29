from __future__ import annotations

import hashlib
import json
from dataclasses import FrozenInstanceError

import pytest

from waferqeq_compiler.a2_explicit_portfolio import (
    A2ExplicitCandidatePortfolio,
    A2ExplicitTreeCandidateSpec,
    A2PortfolioSourceBinding,
    EXPLICIT_CANDIDATE_FAMILY_PREFIX,
    candidate_id_from_explicit_family,
    explicit_candidate_families,
    explicit_candidate_for_family,
    explicit_candidate_portfolio_record,
    explicit_candidate_portfolio_sha256,
    explicit_family_is_registered,
    family_for_candidate_id,
    is_explicit_candidate_family,
)
from waferqeq_compiler.ir import MulticastTree


class _StringSubclass(str):
    pass


class _TupleSubclass(tuple):
    pass


def _tree(
    *,
    value_id: int,
    root_pe: int,
    middle_pe: int,
) -> MulticastTree:
    return MulticastTree(
        value_id=value_id,
        root_pe=root_pe,
        terminal_pes=(0, root_pe),
        edges=((middle_pe, 0), (root_pe, middle_pe)),
    )


def _portfolio() -> A2ExplicitCandidatePortfolio:
    entries = (
        A2ExplicitTreeCandidateSpec(
            candidate_id="role0-closed-form",
            tree=_tree(value_id=0, root_pe=4, middle_pe=1),
        ),
        A2ExplicitTreeCandidateSpec(
            candidate_id="role1-sensitivity",
            tree=_tree(value_id=1, root_pe=5, middle_pe=2),
        ),
    )
    bindings = (
        A2PortfolioSourceBinding(
            name="geometry-receipt",
            sha256="0" * 64,
        ),
        A2PortfolioSourceBinding(
            name="optimizer-source",
            sha256="1" * 64,
        ),
    )
    return A2ExplicitCandidatePortfolio(
        portfolio_id="experiment017-primary-sham-v1",
        workload_sha256="f" * 64,
        entries=entries,
        source_bindings=bindings,
    )


def test_family_round_trip_and_exact_portfolio_membership() -> None:
    portfolio = _portfolio()
    family = family_for_candidate_id("role0-closed-form")
    assert family == (
        f"{EXPLICIT_CANDIDATE_FAMILY_PREFIX}role0-closed-form"
    )
    assert candidate_id_from_explicit_family(family) == "role0-closed-form"
    assert is_explicit_candidate_family(family) is True
    assert explicit_family_is_registered(portfolio, family) is True
    assert (
        explicit_candidate_for_family(portfolio, family)
        == portfolio.entries[0]
    )
    assert explicit_candidate_families(portfolio) == tuple(
        entry.family for entry in portfolio.entries
    )

    syntactically_valid_but_unregistered = family_for_candidate_id("other")
    assert is_explicit_candidate_family(
        syntactically_valid_but_unregistered
    )
    assert not explicit_family_is_registered(
        portfolio,
        syntactically_valid_but_unregistered,
    )
    assert (
        explicit_candidate_for_family(
            portfolio,
            syntactically_valid_but_unregistered,
        )
        is None
    )

    for invalid in (
        "pruned-xy",
        EXPLICIT_CANDIDATE_FAMILY_PREFIX,
        f"{EXPLICIT_CANDIDATE_FAMILY_PREFIX}Uppercase",
        f"{EXPLICIT_CANDIDATE_FAMILY_PREFIX}has space",
        7,
        None,
    ):
        assert candidate_id_from_explicit_family(invalid) is None
        assert is_explicit_candidate_family(invalid) is False
        assert explicit_family_is_registered(portfolio, invalid) is False


def test_record_is_complete_and_sha_is_canonical() -> None:
    portfolio = _portfolio()
    record = explicit_candidate_portfolio_record(portfolio)
    assert record == {
        "entries": [
            {
                "candidate_id": "role0-closed-form",
                "family": (
                    f"{EXPLICIT_CANDIDATE_FAMILY_PREFIX}"
                    "role0-closed-form"
                ),
                "tree": {
                    "edges": [[1, 0], [4, 1]],
                    "root_pe": 4,
                    "terminal_pes": [0, 4],
                    "value_id": 0,
                },
            },
            {
                "candidate_id": "role1-sensitivity",
                "family": (
                    f"{EXPLICIT_CANDIDATE_FAMILY_PREFIX}"
                    "role1-sensitivity"
                ),
                "tree": {
                    "edges": [[2, 0], [5, 2]],
                    "root_pe": 5,
                    "terminal_pes": [0, 5],
                    "value_id": 1,
                },
            },
        ],
        "portfolio_id": "experiment017-primary-sham-v1",
        "schema": "waferqeq.a2-explicit-candidate-portfolio",
        "schema_version": 1,
        "source_bindings": [
            {"name": "geometry-receipt", "sha256": "0" * 64},
            {"name": "optimizer-source", "sha256": "1" * 64},
        ],
        "workload_sha256": "f" * 64,
    }
    expected_bytes = json.dumps(
        record,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    assert explicit_candidate_portfolio_sha256(portfolio) == hashlib.sha256(
        expected_bytes
    ).hexdigest()
    assert explicit_candidate_portfolio_record(portfolio) is not record


def test_portfolio_requires_canonical_order_and_unique_identities() -> None:
    portfolio = _portfolio()
    with pytest.raises(ValueError, match="canonically sorted"):
        A2ExplicitCandidatePortfolio(
            portfolio_id=portfolio.portfolio_id,
            workload_sha256=portfolio.workload_sha256,
            entries=tuple(reversed(portfolio.entries)),
            source_bindings=portfolio.source_bindings,
        )
    with pytest.raises(ValueError, match="globally unique"):
        A2ExplicitCandidatePortfolio(
            portfolio_id=portfolio.portfolio_id,
            workload_sha256=portfolio.workload_sha256,
            entries=(
                portfolio.entries[0],
                A2ExplicitTreeCandidateSpec(
                    candidate_id=portfolio.entries[0].candidate_id,
                    tree=_tree(value_id=1, root_pe=5, middle_pe=2),
                ),
            ),
            source_bindings=portfolio.source_bindings,
        )
    with pytest.raises(ValueError, match="value/tree pair"):
        A2ExplicitCandidatePortfolio(
            portfolio_id=portfolio.portfolio_id,
            workload_sha256=portfolio.workload_sha256,
            entries=(
                portfolio.entries[0],
                A2ExplicitTreeCandidateSpec(
                    candidate_id="role0-duplicate-tree",
                    tree=portfolio.entries[0].tree,
                ),
            ),
            source_bindings=portfolio.source_bindings,
        )
    with pytest.raises(ValueError, match="canonically sorted"):
        A2ExplicitCandidatePortfolio(
            portfolio_id=portfolio.portfolio_id,
            workload_sha256=portfolio.workload_sha256,
            entries=portfolio.entries,
            source_bindings=tuple(reversed(portfolio.source_bindings)),
        )
    with pytest.raises(ValueError, match="names must be unique"):
        A2ExplicitCandidatePortfolio(
            portfolio_id=portfolio.portfolio_id,
            workload_sha256=portfolio.workload_sha256,
            entries=portfolio.entries,
            source_bindings=(
                portfolio.source_bindings[0],
                A2PortfolioSourceBinding(
                    name=portfolio.source_bindings[0].name,
                    sha256="2" * 64,
                ),
            ),
        )


def test_invalid_types_and_noncanonical_identifiers_are_rejected() -> None:
    tree = _tree(value_id=0, root_pe=4, middle_pe=1)
    for candidate_id in (
        "",
        "Uppercase",
        "has space",
        "-leading",
        "x" * 97,
    ):
        with pytest.raises(ValueError, match="candidate_id"):
            A2ExplicitTreeCandidateSpec(
                candidate_id=candidate_id,
                tree=tree,
            )
    with pytest.raises(TypeError, match="MulticastTree"):
        A2ExplicitTreeCandidateSpec(
            candidate_id="valid",
            tree=object(),  # type: ignore[arg-type]
        )
    source_bindings = (
        A2PortfolioSourceBinding(name="source", sha256="a" * 64),
    )
    valid_entry = A2ExplicitTreeCandidateSpec(
        candidate_id="valid",
        tree=tree,
    )
    with pytest.raises(ValueError, match="portfolio_id"):
        A2ExplicitCandidatePortfolio(
            portfolio_id="Invalid",
            workload_sha256="f" * 64,
            entries=(valid_entry,),
            source_bindings=source_bindings,
        )
    with pytest.raises(ValueError, match="workload_sha256"):
        A2ExplicitCandidatePortfolio(
            portfolio_id="valid",
            workload_sha256="F" * 64,
            entries=(valid_entry,),
            source_bindings=source_bindings,
        )
    with pytest.raises(ValueError, match="entries must be a nonempty tuple"):
        A2ExplicitCandidatePortfolio(
            portfolio_id="valid",
            workload_sha256="f" * 64,
            entries=(),
            source_bindings=source_bindings,
        )
    with pytest.raises(ValueError, match="source_bindings must be a nonempty"):
        A2ExplicitCandidatePortfolio(
            portfolio_id="valid",
            workload_sha256="f" * 64,
            entries=(valid_entry,),
            source_bindings=(),
        )
    with pytest.raises(ValueError, match="sha256"):
        A2PortfolioSourceBinding(
            name="source",
            sha256="A" * 64,
        )
    with pytest.raises(ValueError, match="source binding name"):
        A2PortfolioSourceBinding(
            name="../source",
            sha256="a" * 64,
        )


def test_portfolio_objects_are_frozen() -> None:
    portfolio = _portfolio()
    with pytest.raises(FrozenInstanceError):
        portfolio.portfolio_id = "changed"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        portfolio.entries[0].candidate_id = "changed"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        portfolio.source_bindings[0].sha256 = "f" * 64  # type: ignore[misc]

def test_public_portfolio_consumers_revalidate_postconstruction_mutation() -> None:
    portfolio = _portfolio()
    family = portfolio.entries[0].family
    object.__setattr__(portfolio, "workload_sha256", "not-a-digest")

    for consumer in (
        lambda: explicit_candidate_portfolio_record(portfolio),
        lambda: explicit_candidate_portfolio_sha256(portfolio),
        lambda: explicit_candidate_families(portfolio),
        lambda: explicit_candidate_for_family(portfolio, family),
        lambda: explicit_family_is_registered(portfolio, family),
    ):
        with pytest.raises(ValueError, match="workload_sha256"):
            consumer()

def test_builtin_scalar_and_tuple_types_are_exact_authority_boundaries() -> None:
    portfolio = _portfolio()
    tree = portfolio.entries[0].tree
    for candidate_id in (
        _StringSubclass("role0-closed-form"),
        _StringSubclass("other"),
    ):
        with pytest.raises(ValueError, match="candidate_id"):
            A2ExplicitTreeCandidateSpec(candidate_id=candidate_id, tree=tree)
        assert candidate_id_from_explicit_family(
            _StringSubclass(f"{EXPLICIT_CANDIDATE_FAMILY_PREFIX}{candidate_id}")
        ) is None

    with pytest.raises(ValueError, match="portfolio_id"):
        A2ExplicitCandidatePortfolio(
            portfolio_id=_StringSubclass(portfolio.portfolio_id),
            workload_sha256=portfolio.workload_sha256,
            entries=portfolio.entries,
            source_bindings=portfolio.source_bindings,
        )
    with pytest.raises(ValueError, match="workload_sha256"):
        A2ExplicitCandidatePortfolio(
            portfolio_id=portfolio.portfolio_id,
            workload_sha256=_StringSubclass(portfolio.workload_sha256),
            entries=portfolio.entries,
            source_bindings=portfolio.source_bindings,
        )
    with pytest.raises(ValueError, match="entries must be a nonempty tuple"):
        A2ExplicitCandidatePortfolio(
            portfolio_id=portfolio.portfolio_id,
            workload_sha256=portfolio.workload_sha256,
            entries=_TupleSubclass(),
            source_bindings=portfolio.source_bindings,
        )
    with pytest.raises(
        ValueError,
        match="source_bindings must be a nonempty tuple",
    ):
        A2ExplicitCandidatePortfolio(
            portfolio_id=portfolio.portfolio_id,
            workload_sha256=portfolio.workload_sha256,
            entries=portfolio.entries,
            source_bindings=_TupleSubclass(),
        )
    with pytest.raises(ValueError, match="source binding name"):
        A2PortfolioSourceBinding(
            name=_StringSubclass("geometry-receipt"),
            sha256="0" * 64,
        )
    with pytest.raises(ValueError, match="source binding sha256"):
        A2PortfolioSourceBinding(
            name="geometry-receipt",
            sha256=_StringSubclass("0" * 64),
        )
