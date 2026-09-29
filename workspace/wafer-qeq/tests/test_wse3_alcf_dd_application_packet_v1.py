"""Semantic contract for the additive WaferQEq ALCF DD application packet."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKET = (
    ROOT
    / "docs"
    / "hardware"
    / "WSE3_ALCF_DD_APPLICATION_PACKET_V1_2026-07-28.md"
)


def _text() -> str:
    return PACKET.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_packet_is_additive_draft_and_authorizes_nothing() -> None:
    text = _flat(_text())
    assert "DRAFT / NOT SUBMITTED / OWNER-AND-PI REVIEW REQUIRED" in text
    assert "does not edit or revoke earlier frozen records" in text
    assert (
        "authorizes no application, email, account request, upload, "
        "allocation consumption, or hardware execution"
    ) in text
    assert "No page visit, draft, or repository artifact is an application" in text


def test_alcf_dd_is_primary_route_with_current_program_facts() -> None:
    text = _flat(_text())
    assert "Director's Discretionary" in text
    assert "primary route" in text
    assert "small, rolling, usually three-to-six-month startup awards" in text
    assert "DOE sponsorship is not required" in text
    assert "Cerebras as an available AI accelerator" in text
    assert (
        "https://www.alcf.anl.gov/science/"
        "directors-discretionary-allocation-program"
    ) in text
    assert "https://docs.alcf.anl.gov/ai-testbed/" in text


def test_packet_proves_custom_csl_on_actual_wse3_appliance_mode() -> None:
    text = _flat(_text())
    for required in (
        "four physical CS-3 wafer-scale engines",
        "low-level device code placed and routed over WSE processing elements",
        "Simulator Mode from Appliance Mode on actual Cerebras hardware",
        "`--arch=wse3`",
        "`simulator=False`",
        "comes from the CSL guide",
        "not merely from the generic CS-3 system overview",
    ):
        assert required in text
    assert "https://docs.alcf.anl.gov/ai-testbed/cerebras/" in text
    assert "https://docs.alcf.anl.gov/ai-testbed/cerebras/csl/" in text


def test_worldwide_and_no_fee_basis_is_careful_not_entitlement() -> None:
    text = _flat(_text())
    for required in (
        "without regard to nationality or institutional affiliation",
        "resources through merit review",
        "do not charge user fees for non-proprietary work",
        "ANL-593",
        "worldwide-facing but not automatically worldwide approved",
        "not an account approval",
        "free hardware on demand",
        "user agreement",
        "no program-specific charge",
    ):
        assert required in text
    assert (
        "https://science.osti.gov/User-Facilities/"
        "Frequently-Asked-Questions"
    ) in text
    assert (
        "https://www.alcf.anl.gov/support-center/"
        "get-started/request-account"
    ) in text


def test_professor_is_real_accountable_pi_and_pitch_is_copy_ready() -> None:
    text = _flat(_text())
    assert "preferred PI is a real professor" in text
    assert "The professor is not a nominal sponsor" in text
    for duty in (
        "own the scientific scope and truthfulness",
        "approve and oversee project membership",
        "maintain account approvals and foreign-national documentation",
        "secure institutional open-science",
        "accept negative results",
        "approve the exact final submission",
    ):
        assert duty in text
    pitch = text.split("### Concise professor pitch", 1)[1]
    pitch = pitch.split("## Copy-ready proposal outline", 1)[0]
    assert "WaferQEq asks whether" in pitch
    assert "three-month, fail-fast DD pilot" in pitch
    assert "negative outcome" in pitch


def test_proposal_outline_is_waferqeq_specific_and_fail_fast() -> None:
    text = _flat(_text())
    for required in (
        "complete charge equilibration",
        "source-specific multicast trees",
        "heterogeneous payload packing",
        "causal communication epochs",
        "generic descriptor-driven CSL engine",
        "Environment and line conformance",
        "Generic-engine conformance",
        "Simulator/device concordance",
        "Conditional complete QEq",
        "Report and release",
    ):
        assert required in text
    assert "promises neither acceptance nor speedup" in text


def test_resource_request_is_exact_small_and_conditional() -> None:
    text = _flat(_text())
    for required in (
        "20 CS-3 Appliance-Mode hours, one WSE-3 per job",
        "2 environment hours; 4 conformance hours; 4 calibration hours; "
        "10 conditional QEq hours",
        "100 GiB",
        "At most 20 GiB",
        "One professor/PI and at most two technical members",
        "no four-system parallel job",
        "No dedicated node or reservation requested",
        "must confirm or mechanically translate the accounting unit",
        "Do not submit an invented unit",
    ):
        assert required in text


def test_submission_gates_cover_custody_technical_facility_and_accounts() -> None:
    text = _flat(_text())
    for heading in (
        "### Authority and custody",
        "### Technical readiness",
        "### Facility and resource fit",
        "### Eligibility, accounts, and release",
    ):
        assert heading in text
    for gate in (
        "initial commit, license, immutable proposal tag",
        "current all-untracked state is not submission-ready",
        "generic CSL source is described at its actual status",
        "no blind result has been opened",
        "arbitrary project CSL",
        "required cycle/status outputs",
        "no one is represented as preapproved",
        "Any unchecked gate keeps the status",
        "separately reviewed run packet",
    ):
        assert gate in text


def test_official_source_set_is_complete() -> None:
    text = _text()
    for url in (
        "https://www.alcf.anl.gov/science/directors-discretionary-allocation-program",
        "https://docs.alcf.anl.gov/ai-testbed/",
        "https://docs.alcf.anl.gov/ai-testbed/cerebras/",
        "https://docs.alcf.anl.gov/ai-testbed/cerebras/csl/",
        "https://docs.alcf.anl.gov/account-project-management/allocation-management/",
        "https://www.alcf.anl.gov/support-center/get-started/request-account",
        "https://docs.alcf.anl.gov/policies/accounts/account-sponsorship-retention-policy/",
        "https://science.osti.gov/User-Facilities/Frequently-Asked-Questions",
        "https://docs.alcf.anl.gov/policies/data-and-software-policies/data-policy/",
        "https://docs.alcf.anl.gov/policies/data-and-software-policies/software-policy/",
        "https://my.alcf.anl.gov/accounts/",
    ):
        assert url in text
