from pathlib import Path

import yaml


paths = [
    Path("wafer-qeq-g1-v2/.github/workflows/exp016-d0-source-v3-pretag.yml"),
    Path("wafer-qeq-g1-v2/.github/workflows/exp016-d0-source-v3.yml"),
]
for path in paths:
    yaml.compose(path.read_text(encoding="ascii"))

text = paths[1].read_text(encoding="ascii")
marker = "          python -I -B - <<'PY'\n"
start = text.index(marker) + len(marker)
finish = text.index("\n          PY\n", start)
lines = text[start:finish].splitlines()
assert lines and all(not line or line.startswith("          ") for line in lines)
code = "\n".join(line[10:] if line else "" for line in lines) + "\n"
compile(code, f"{paths[1]}::<embedded-python>", "exec")
print(f"yaml={len(paths)} embedded_python_lines={len(lines)}")
