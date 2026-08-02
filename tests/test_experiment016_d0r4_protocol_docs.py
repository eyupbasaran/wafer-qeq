from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = (
    ROOT
    / "experiments"
    / "016_generic_csl_backend"
    / "D0R4_TARGET_COMPILE_PROTOCOL_2026-08-02.md"
)
SCIENCE_GATE = (
    ROOT / "docs" / "compiler" / "EXP016_D0R4_TARGET_SCIENCE_GATE_2026-08-02.md"
)
TARGET_README = (
    ROOT / "experiments" / "016_generic_csl_backend" / "d0r4_target_v1" / "README.md"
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
        "prospective, one-shot, private, non-runtime protocol",
        "private-d0r4-exp016-target-source-v1",
        "exp016-d0r4-target-compile-v1/run-001",
        "waferqeq-exp016-d0r4-target-compile-v1-attempt run-001\\n",
        "e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050",
        "c28f1b6b7643cc773c9c0ce1801a558339e7a91d4706d49dcdb8d8860adfde3d",
        "f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d",
        "exact-waferqeq-target-compile-recorded",
        "verified-retained-target-compile-failure",
        "compiler_observation_recorded: true",
        "output_custody_recorded: true",
        "eligible_for_f0_closure: true",
        "target_compile_established: false",
        "advances_to_f0: false",
        "output_custody_established: true",
        "advances_to_f0: true",
        "/usr/bin/env -i HOME=/home/ubuntu",
        "d0r4-target-run001-v1.tmux.sock",
        "-f /dev/null new-session -d",
        "launch_exp016_d0r4_target_run001_v1.py",
        "fresh explicit approval",
    )
    for item in required:
        assert item in text
    assert "Only that final closure may advance to F0" in text
    assert "The raw receipt and both verifier results remain non-advancing" in text
    assert "Existing-server reuse and automatic retry are forbidden" in text
    assert "It must not be executed" in text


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


def test_protocol_places_input_digest_in_closure_and_bounds_threat_model() -> None:
    text = _ascii_lf_text(PROTOCOL)
    flat = " ".join(text.split())
    assert (
        "The closure independently binds the canonical-JSON SHA-256 digest of "
        "those same five input rows."
    ) in flat
    assert "mode-0700 campaign, seal, and staging namespaces" in flat
    assert "owner-controlled repository provenance directory" in flat
    assert "must not be writable by group or other" in flat
    assert "malicious root or same-UID actor" in text
    assert "fully descriptor-relative `openat`/`renameat2` design" in flat
    assert "uninterrupted inode custody against such an actor is outside" in flat
    assert "seal, staging, and closure namespaces" not in flat
    assert (
        "the five authenticated input rows, their canonical-JSON SHA-256 digest"
        not in flat
    )


def test_target_readme_keeps_package_non_authorizing() -> None:
    text = _ascii_lf_text(TARGET_README)
    assert "`launch_enabled` false" in text
    assert "fresh approval" in text
    assert "Compilation, even if successful" in text
