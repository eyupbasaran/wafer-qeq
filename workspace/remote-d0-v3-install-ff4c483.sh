set -euo pipefail
umask 022
export LANG=C.UTF-8
export LC_ALL=C.UTF-8
export TZ=UTC
export PYTHONHASHSEED=0
export PYTHONDONTWRITEBYTECODE=1
export PYTHONNOUSERSITE=1
export PYTHONUTF8=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export PIP_CONFIG_FILE=/dev/null
export PIP_DISABLE_PIP_VERSION_CHECK=1
export PIP_NO_INPUT=1
export PIP_NO_CACHE_DIR=1
export PIP_INDEX_URL=https://pypi.org/simple
export PIP_EXTRA_INDEX_URL=
export PIP_FIND_LINKS=
export PIP_TRUSTED_HOST=
target=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-ff4c483
state=/home/ubuntu/wafer-qeq-d0-v3-rehearsal-state-ff4c483
venv="$state/venv"
test ! -e "$state"
install -d -m 700 "$state"
python3 -I -m venv "$venv"
"$venv/bin/python" -I -m pip install \
  --require-hashes \
  --only-binary=:all: \
  --no-cache-dir \
  --no-deps \
  -r "$target/requirements/linux-py312-dev-formal.txt"
"$venv/bin/python" -I -m pip check
"$venv/bin/python" -I -c 'import platform, sys; assert platform.python_implementation() == "CPython"; assert sys.version_info[:3] == (3, 12, 3)'
"$venv/bin/python" -I -m ruff --version
"$venv/bin/python" -I -m pytest --version
test -z "$(git -C "$target" status --porcelain=v1 --untracked-files=all)"
printf 'fresh_amended_venv_ready=%s\n' "$venv"
