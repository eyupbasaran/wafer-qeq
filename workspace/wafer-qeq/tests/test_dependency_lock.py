from __future__ import annotations

import re
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "requirements" / "linux-py311-dev-formal.txt"
BUILD_INPUT = ROOT / "requirements" / "linux-py311-build.in"
BUILD_LOCK = ROOT / "requirements" / "linux-py311-build.txt"
README = ROOT / "requirements" / "README.md"
TOOL_LOCK = ROOT / "requirements" / "uv-linux-x86_64.txt"

PACKAGE_LINE = re.compile(
    r"^(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)==(?P<version>[^\s;\\]+)\s*\\?$"
)
HASH_LINE = re.compile(r"^\s+--hash=sha256:(?P<digest>[0-9a-f]{64})\s*\\?$")


def _normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _direct_dependency_names() -> set[str]:
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = metadata["project"]
    requirements = list(project["dependencies"])
    extras = project["optional-dependencies"]
    requirements.extend(extras["dev"])
    requirements.extend(extras["formal"])
    return {
        _normalize(re.match(r"[A-Za-z0-9][A-Za-z0-9._-]*", value).group())
        for value in requirements
    }


def _parse_lock(text: str) -> dict[str, tuple[str, set[str]]]:
    packages: dict[str, tuple[str, set[str]]] = {}
    current: str | None = None

    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line or line.startswith("#") or line.startswith("    #"):
            continue

        package_match = PACKAGE_LINE.fullmatch(line)
        if package_match:
            name = _normalize(package_match.group("name"))
            assert name not in packages, (
                f"duplicate package at line {line_number}: {name}"
            )
            packages[name] = (package_match.group("version"), set())
            current = name
            continue

        hash_match = HASH_LINE.fullmatch(line)
        assert hash_match is not None, (
            f"unexpected lock syntax at line {line_number}: {line}"
        )
        assert current is not None, f"orphan hash at line {line_number}"
        packages[current][1].add(hash_match.group("digest"))

    return packages


def test_linux_lock_is_fully_pinned_hashed_and_covers_pyproject() -> None:
    text = LOCK.read_text(encoding="utf-8")
    packages = _parse_lock(text)

    assert packages
    assert _direct_dependency_names() <= packages.keys()
    assert all(version and hashes for version, hashes in packages.values())
    assert "colorama" not in packages
    assert " @ " not in text
    assert "-e " not in text


def test_linux_lock_records_target_and_resolution_inputs() -> None:
    text = LOCK.read_text(encoding="utf-8")

    expected_fragments = (
        "python -m uv pip compile pyproject.toml",
        "--extra dev",
        "--extra formal",
        "--python-version 3.11.15",
        "--python-platform x86_64-manylinux_2_39",
        "--resolution highest",
        "--prerelease disallow",
        "--only-binary :all:",
        "--no-sources",
        "--generate-hashes",
        "--exclude-newer 2026-07-26T00:00:00Z",
    )
    for fragment in expected_fragments:
        assert fragment in text


def test_build_bootstrap_is_fully_pinned_and_hashed() -> None:
    build_input = BUILD_INPUT.read_text(encoding="utf-8")
    packages = _parse_lock(BUILD_LOCK.read_text(encoding="utf-8"))

    assert "setuptools>=68" in build_input
    assert packages.keys() == {"packaging", "pip", "setuptools", "wheel"}
    assert all(version and hashes for version, hashes in packages.values())


def test_lock_generator_is_version_and_hash_pinned() -> None:
    readme = README.read_text(encoding="utf-8")
    tool_lock = TOOL_LOCK.read_text(encoding="utf-8")

    assert "uv==0.11.32" in readme
    packages = _parse_lock(tool_lock)
    assert packages.keys() == {"uv"}
    assert packages["uv"][0] == "0.11.32"
    assert packages["uv"][1] == {
        "3da76cd4e2697de30928b8a8524bd39183ac1e08cb7e72833807c022b7cba6c4"
    }
