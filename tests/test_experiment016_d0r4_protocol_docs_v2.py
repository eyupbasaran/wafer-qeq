from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = (
    ROOT
    / "experiments"
    / "016_generic_csl_backend"
    / "D0R4_V2_TARGET_COMPILE_RECOVERY_PROTOCOL_2026-08-02.md"
)
SCIENCE_GATE = (
    ROOT / "docs" / "compiler" / "EXP016_D0R4_V2_TARGET_SCIENCE_GATE_2026-08-02.md"
)
TARGET_README = (
    ROOT / "experiments" / "016_generic_csl_backend" / "d0r4_target_v2" / "README.md"
)
V1_DIAGNOSTIC = (
    ROOT / "provenance" / "d0r4" / "exp016-d0r4-v1-preclaim-diagnostic-v1.json"
)


def _ascii_lf_text(path: Path) -> str:
    payload = path.read_bytes()
    assert not payload.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in payload
    text = payload.decode("ascii")
    assert text.endswith("\n")
    assert all(line == line.rstrip() for line in text.splitlines())
    return text


def test_protocol_binds_exact_nonpromotable_target_observation() -> None:
    text = _ascii_lf_text(PROTOCOL)
    required = (
        "Status: prospective, compiler-free qualification only",
        "private-d0r4-exp016-target-source-v2",
        "exp016-d0r4-target-compile-v2/run-001",
        "waferqeq-exp016-d0r4-target-compile-v2-attempt run-001\\n",
        "e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050",
        "f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d",
        "09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32",
        "2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662",
        "sdk_readiness.record_authority",
        "raw success receipt and both verifier modes remain nonadvancing",
        "/usr/bin/env -i HOME=/home/ubuntu",
        "d0r4-target-run001-v2.tmux.sock",
        "-f /dev/null new-session -d",
        "launch_exp016_d0r4_target_run001_v2.py",
        "fresh explicit approval",
    )
    for item in required:
        assert item in text
    assert "positive authenticated v2 closure" in text
    assert "advance to F0" in text
    assert "grants no execution authority" in text


def test_science_gate_preserves_t0_through_t5_claim_ladder() -> None:
    text = _ascii_lf_text(SCIENCE_GATE)
    flat = " ".join(text.split())
    for gate in ("T0:", "T1:", "T2:", "T3:", "T4:", "T5:"):
        assert gate in text
    assert "not a paper result by itself" in text
    assert "Only that closure can establish exact target acceptance" in flat
    assert "the receipt and verifier results remain non-advancing" in flat
    assert "host wall time or one inner transfer" in text
    assert "Without T5" in text


def test_protocol_binds_v2_closure_and_core_seal_namespaces() -> None:
    text = _ascii_lf_text(PROTOCOL)
    flat = " ".join(text.split())
    for required in (
        "build_exp016_d0r4_target_compile_closure_record_v2.py",
        "exp016-d0r4-target-compile-closure-schema-v2.json",
        "exp016-d0r4-core-evidence-seal-manifest-schema-v2.json",
        "seal-v1",
        "canonical archive-format suffix",
        "Every negative or infrastructure outcome remains terminal",
    ):
        assert required in flat


def test_target_readme_keeps_package_non_authorizing() -> None:
    text = _ascii_lf_text(TARGET_README)
    assert "`launch_enabled: false`" in text
    assert "`execution_authorized: false`" in text
    assert "byte-identical" in text
    assert "grants no compiler" in text
    assert "fresh explicit" in text


def test_v2_recovery_keeps_v1_immutable_and_toolchain_unlaunched() -> None:
    text = _ascii_lf_text(PROTOCOL)
    flat = " ".join(text.split())
    for required in (
        "97c23abc41634bedcbcaea1c17d8842ea04a4200",
        "9e074d378144848719869cbbb82e72cf2662c52e",
        "D0R4 v1",
        "not authorized for another launch",
        "compiler_observation",
        "false",
        "true",
        "byte-identical",
        "fresh explicit approval",
    ):
        assert required in flat
    assert "campaign parent, campaign, and claim remained absent" in flat
    assert "zero version-probe, compiler, runtime, simulator, and WSE launches" in flat


def test_v1_diagnostic_is_explicitly_reconstructed_and_non_authorizing() -> None:
    text = _ascii_lf_text(V1_DIAGNOSTIC)
    for required in (
        '"attempt_consumed":false',
        '"campaign_root_absent_postflight":true',
        '"failure_before_create_attempt":true',
        '"compiler":0',
        '"record_was_qualified":true',
        '"original_tmux_pane_stdout_retained":false',
        '"raw_original_equivalence_claimed":false',
    ):
        assert required in text
