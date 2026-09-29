# Reproducible Python dependency layer

`linux-py311-dev-formal.txt` is the hash-checked dependency lock for the
public source-only CI lane. `linux-py311-build.txt` separately pins the pip,
setuptools, and wheel bootstrap needed for a non-isolated project install.
Both target:

- Ubuntu 24.04, x86-64 (glibc 2.39)
- CPython 3.11.15
- the base dependencies and the `dev` and `formal` extras declared in
  `pyproject.toml`

Install the build bootstrap first, then the dependency layer. The first
`python -m pip` invocation uses the pip bundled with the runner only to
replace the bootstrap with the committed, hash-checked versions:

```bash
python -m pip install \
  --require-hashes \
  --only-binary=:all: \
  -r requirements/linux-py311-build.txt
python -m pip install \
  --require-hashes \
  --only-binary=:all: \
  -r requirements/linux-py311-dev-formal.txt
python -m pip install --no-deps --no-build-isolation .
python -m pytest
python -m ruff check .
```

The final install uses the already pinned setuptools and wheel instead of
creating an unpinned PEP 517 build-isolation environment.

## Regeneration

Regenerate on Ubuntu 24.04 x86-64 with CPython 3.11.15. The bootstrap file
pins `uv==0.11.32` and the SHA-256 of its Linux x86-64 wheel.

```bash
python -m venv .venv-lock
. .venv-lock/bin/activate
python -m pip install \
  --require-hashes \
  --only-binary=:all: \
  -r requirements/uv-linux-x86_64.txt
python -m uv pip compile pyproject.toml \
  --extra dev \
  --extra formal \
  --python-version 3.11.15 \
  --python-platform x86_64-manylinux_2_39 \
  --resolution highest \
  --prerelease disallow \
  --only-binary :all: \
  --no-sources \
  --generate-hashes \
  --exclude-newer 2026-07-26T00:00:00Z \
  --output-file requirements/linux-py311-dev-formal.txt \
  --custom-compile-command "python -m uv pip compile pyproject.toml --extra dev --extra formal --python-version 3.11.15 --python-platform x86_64-manylinux_2_39 --resolution highest --prerelease disallow --only-binary :all: --no-sources --generate-hashes --exclude-newer 2026-07-26T00:00:00Z --output-file requirements/linux-py311-dev-formal.txt"
python -m uv pip compile requirements/linux-py311-build.in \
  --python-version 3.11.15 \
  --python-platform x86_64-manylinux_2_39 \
  --resolution highest \
  --prerelease disallow \
  --only-binary :all: \
  --no-sources \
  --generate-hashes \
  --exclude-newer 2026-07-26T00:00:00Z \
  --output-file requirements/linux-py311-build.txt \
  --custom-compile-command "python -m uv pip compile requirements/linux-py311-build.in --python-version 3.11.15 --python-platform x86_64-manylinux_2_39 --resolution highest --prerelease disallow --only-binary :all: --no-sources --generate-hashes --exclude-newer 2026-07-26T00:00:00Z --output-file requirements/linux-py311-build.txt"
```

CPython 3.11.15 is intentional: it is the latest 3.11 security release at
the cutoff, and the official `actions/python-versions` manifest provides a
`linux-24.04-x64` asset for `actions/setup-python`. Python 3.11 remains in
security support until October 2027. The authoritative records are the
[`actions/python-versions` manifest](https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json),
its [3.11.15 release](https://github.com/actions/python-versions/releases/tag/3.11.15-27649667267),
and [PEP 664](https://peps.python.org/pep-0664/).

The upload cutoff makes clean resolution insensitive to packages published
after the lock date. A package index can still delete or yank an older file;
the committed pins and hashes remain the authority, but availability is an
external dependency.

## Validation status

On 2026-07-26, `uv==0.11.32` resolved the dependency-aware Linux target in
hash-required dry-run mode. Pip 23.2.1 then selected and SHA-256-verified all
11 required CPython 3.11/manylinux or platform-independent wheels for the two
locks in cross-target download mode. A fresh temporary environment also
installed the build lock and built and installed WaferQEq with
`--no-deps --no-build-isolation`.

An actual pip install on an Ubuntu 24.04 runner is still required before the
CI lane can be called validated. Pip evaluates environment markers on the
host even during a cross-platform download, so a Windows-hosted dependency
walk incorrectly requests pytest's Windows-only `colorama` dependency. The
Linux resolver correctly excludes it; the cross-target pip check therefore
used `--no-deps` only after the dependency-aware Linux dry run had closed the
graph. The Ubuntu image, `actions/setup-python` action revision, CPython
binary provisioning, and package-index availability remain outside these
requirements files and must be sealed by the workflow and release record.

## Scope boundary

This lock covers only the ordinary Python dependency graph. It does **not**
install or pin the Cerebras SDK, CSL compiler, appliance software, drivers,
or fabric-simulator environment. Those components must remain in a separate,
approved Cerebras environment and follow their own version, access, and
license controls.

The CI pins are also not a retroactive replacement for the already validated
local scientific environment. That environment used Python 3.11.7, NumPy
2.4.4, SciPy 1.17.1, pytest 9.0.3, and Ruff 0.15.21. The CI resolution is a
new source-validation closure; numerical claims remain tied to their recorded
environment and must not be silently recomputed or relabeled with these CI
versions.
