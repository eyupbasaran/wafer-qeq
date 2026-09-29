from __future__ import annotations

import hashlib
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LADDER = (
    ROOT
    / "docs"
    / "hardware"
    / "EXPERIMENT017_SIMULATOR_TO_WSE3_LADDER_2026-07-27.md"
)
CAMPAIGN = (
    ROOT / "diagnostics" / "experiment017-primary-sham-local-windows-campaign-a-v1"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _text() -> str:
    return LADDER.read_text(encoding="utf-8")

def _normalized_text() -> str:
    return re.sub(r"\s+", " ", _text())


def test_gate_matrix_and_live_status_are_exact() -> None:
    text = _text()
    table_gates = re.findall(r"^\| (E17-L\d+) \|", text, flags=re.MULTILINE)

    assert table_gates == [f"E17-L{index}" for index in range(13)]
    assert (
        "**Status:** prospective execution plan; not a preregistration and not evidence"
        in text
    )
    assert "has passed local gate **E17-L0** but has not passed" in text
    assert "552 of its 560 cells" in text
    assert "Campaign B is absent" in text
    assert "E17-L10a then E17-L10b" in text
    assert (
        "No Experiment 017 CSL image has been generated, compiled, audited, or" in text
    )


def test_live_sentinel_inventory_and_concurrency_disclosure_are_exact() -> None:
    text = _text()
    expected = {
        0: (
            71542,
            "8fc676eadbbc4935b47be185cd1edd933142667a79281ac3e53a480b0bb3a947",
        ),
        1: (
            84402,
            "82a458c1145aa36a584172f077ba841fa0a6724d0a303ca82ad3c5bd03e7edd7",
        ),
        78: (
            96459,
            "b6323c5451718c33a2abfe74c1922d57f366d601dbd2c6f5cef03d5f14939be5",
        ),
        79: (
            150025,
            "c6975cd5b592e3f214ad4eba568ef05dce399aa9b7acb6730ee1201c2ed6dab8",
        ),
        146: (
            63644,
            "728498167684c4b18876d3128c0f39245b0b75bfd71e8a4807c6916d75b14f49",
        ),
        147: (
            104803,
            "deeae63c73e81643f0166b062173d33e97d4a16716ffc909f66e8d63ac3a678d",
        ),
        204: (
            136906,
            "4404221804d5f24c1fb051681e02a017b330ad874dc674805dfdeb1f3ac2e0d9",
        ),
        205: (
            193518,
            "98de55d7f44256f5ad067c7dd2f1009ae5738671b308afc16a1857a373d3eebc",
        ),
    }
    files = sorted((CAMPAIGN / "shards").glob("outcome-*.json"))

    assert [int(path.stem.split("-")[1]) for path in files] == list(expected)
    for ordinal, (size, digest) in expected.items():
        path = CAMPAIGN / "shards" / f"outcome-{ordinal:04d}.json"
        assert path.stat().st_size == size
        assert _sha256(path) == digest
        assert digest in text

    assert "PID `29784`" in text
    assert "`2026-07-27T17:40:30` Europe/Istanbul" in text
    assert "`2026-07-27T17:41:44` through `2026-07-27T17:41:57`" in text
    assert "administrative wall time, throughput" in text
    assert "permanently ineligible" in text
    assert "must never be described as uncontended" in text


def test_hard_dependency_chain_places_authority_and_physical_gates_correctly() -> None:
    text = _text()
    chain = text.split("The hard dependency chain is:", 1)[1].split("```", 2)[1]
    stages = (
        "retain the eight shards",
        "freeze the prospective compiler cohort",
        "complete local Campaign A",
        "complete structural and source-conformance gates",
        "close global G0 and backend execution authority",
        "run the non-promotable observation compile",
        "run independently audited qualifying compiles",
        "pass authenticated timer-free Fabric correctness",
        "run retained Fabric cycles and chemistry/null campaigns",
        "pass target-side untimed physical qualification (L10a)",
        "run disjoint non-retained physical calibration (L10b)",
        "blind-custody the physical analysis",
        "run the retained physical WSE-3 cohort",
        "independently regenerate and seal",
    )
    positions = [chain.index(stage) for stage in stages]

    assert positions == sorted(positions)
    assert "No E17-L5 observation compile may launch until:" in text
    assert "B0 executable-readiness/runbook is executed on Linux" in text
    assert "with zero skipped or caller-asserted requirements" in text


def test_compiler_cohort_and_namespace_mapping_are_outcome_independent() -> None:
    text = _normalized_text()
    required = (
        "prospective compiler-cohort base freeze is now complete and independently verified",
        "490 base records: 292 current-plan members, 192 restricted fixed-state topology representatives, and 6 exact zero-edge/ local-only controls",
        "`compiler_cohort_freeze_v1.json` | 197,478",
        "27ad7b115601184b55e33579f7177efdb88e0b14d9e024a0d27ad198c3ff845f",
        "19690a6855ddbdc773e0ad4576361e5a95dbfd3ff5197a2a800d981c8482b429",
        "acbf2134aaafd2ec44582bc5f25c9b761af3e73a99fd9f53dab81069ee3e72c8",
        "ca7a1d27f83c4f21c84ed7d6d30bc24b9f72acb7a869d7943d0d75b3b13087ed",
        "14ed7e229ac622c19ee3fe7223beeb715ab461b3a80beb8a71544b031942cc74",
        "3312eee91d45f81a232596a1ef48c116a13e110ec1a95fb416e0776e2631f77c",
        "the complete three-case by two-arm cross product",
        "`(main_benchmark_fixed_tree_sha256, sham_fixed_tree_sha256)` topology key",
        "Membership is additive-only after the base",
        "no base member may be deleted or replaced",
        "diagnostics/experiment017-compiler-cohort-preclosure-draft-v1",
        "No optimizer or causal outcome execution occurred between that incomplete draft",
        "combined verification is green",
        "remaining 552 Campaign A cells may resume under the existing append-only lifecycle",
        "This does not pass E17-L4",
        "common descriptor-engine source generation is still pending",
        "outcome-analysis `G0` | E17-L0",
        "outcome-analysis `G1`, `G2` | E17-L1",
        "outcome-analysis `G3`, `G4` | E17-L2",
        "outcome-analysis `G5` | E17-L3",
        "causal protocol `G1` through `G9` | E17-L2",
        "causal protocol `G10` | applicable runtime/hardware barrier spanning E17-L7 through E17-L11",
    )
    for statement in required:
        assert statement in text

    assert "Before any additional E17-L1 or E17-L2 outcome field is read" not in text

def test_fabric_authority_and_resource_contract_is_not_a_static_boolean() -> None:
    text = _normalized_text()
    required = (
        "at least 30% of every available finite",
        "local memory, instruction storage, routes, colors, queues, task slots, DSRs",
        "purpose-bound, non-serializable, one-shot launch authority",
        "JSON or reconstructed Python",
        "authenticate the production runtime adapter",
        "read back input/program bytes",
        "poison",
        "ordered trace semantics",
        "negative mutations over image/tree identity",
        "authority reuse, and cleanup",
        "cgroup/pidfd custody and `populated 0`",
        "A host replay cannot substitute for device",
    )
    for statement in required:
        assert statement in text


def test_physical_estimand_ci_model_multiplicity_and_blinding_are_frozen() -> None:
    text = _normalized_text()
    required = (
        "d[k,b] = ln(t_C[k,b]) - ln(t_A[k,b])",
        "S[k] = exp(median_b(d[k,b]))",
        "S = exp(mean_k(ln(S[k])))",
        "ties are not faster",
        "exactly 30 valid complete paired blocks per case",
        "lower exact denominator of 20",
        "invalidates its whole C/A block",
        "no single-arm salvage, imputation, result-based exclusion, or unscheduled",
        "exactly 100,000 stratified paired-block bootstrap replicates",
        "`Generator(PCG64)`",
        "linear 2.5th and 97.5th",
        "S >= 1.25",
        "lower 95% bootstrap confidence limit for S > 1.0",
        "fraction of K with S[k] > 1 >= 0.80",
        "Spearman correlation of predicted and observed times using midranks",
        "fewer than 12 exact matched cells",
        "upper 95% MAPE confidence limit",
        "lower 95% Spearman confidence limit",
        "hierarchical gatekeeping at familywise alpha `0.05`",
        "Holm correction at two-sided familywise alpha `0.05`",
        "designated custodian releases the complete dataset",
        "only after the frozen terminal ledger is closed",
        "selective unblinding, selective release",
    )
    for statement in required:
        assert statement in text