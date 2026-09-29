"""Capture bounded local parser unit tests into one exclusive new result directory."""
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
out = HERE / "parser-tests-v1"
out.mkdir(exist_ok=False)
stream = io.StringIO()
suite = unittest.defaultTestLoader.discover(str(HERE), pattern="test_horizontal_parser.py")
result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
text = stream.getvalue()
(out / "tests.txt").write_text(text, encoding="utf-8")
metadata = {
    "status": "PASS" if result.wasSuccessful() else "FAIL",
    "tests_run": result.testsRun,
    "failures": len(result.failures), "errors": len(result.errors),
    "recorded_utc": datetime.now(timezone.utc).isoformat(),
    "files": {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
              for name in ("parse_horizontal_log.py", "test_horizontal_parser.py", "run_parser_tests.py")},
    "scope": "Local parser/custody and synthetic forwarding tests; no remote or device execution.",
}
(out / "result.json").write_text(json.dumps(metadata, indent=2)+"\n", encoding="utf-8")
print(text)
print(json.dumps(metadata, indent=2))
sys.exit(0 if result.wasSuccessful() else 1)
