"""One pinned VM lifecycle call with a durable intent; never retry a launch."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
CONTROL = HERE.parent / "vm_control_20260914/vm_control.py"
PIN = "2780539c3ca2622fd5ebdb1ceac490864696729417e024732b67e6544d32cc94"
DEADLINE = dt.datetime(2026, 10, 3, 10, tzinfo=dt.timezone.utc)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["status", "start"])
    parser.add_argument("capture")
    args = parser.parse_args()
    assert hashlib.sha256(CONTROL.read_bytes()).hexdigest() == PIN
    assert (DEADLINE - dt.datetime.now(dt.timezone.utc)).total_seconds() > 600
    capture = HERE / args.capture
    assert capture.parent == HERE
    capture.mkdir(exist_ok=False)
    intent = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(), "action": args.action,
              "controller_sha256": PIN, "timeout_seconds": 285, "automatic_retry": False}
    with (capture / "intent.json").open("x", encoding="utf-8") as f:
        json.dump(intent, f, indent=2)
    start = time.monotonic()
    with (capture / "stdout.txt").open("xb") as out, (capture / "stderr.txt").open("xb") as err:
        try:
            result = subprocess.run([sys.executable, "-B", str(CONTROL), args.action],
                                    stdout=out, stderr=err, timeout=285)
            record = {"returncode": result.returncode, "uncertain": result.returncode != 0}
        except subprocess.TimeoutExpired:
            record = {"returncode": None, "uncertain": True, "timeout": True}
    record.update(wall_seconds=time.monotonic()-start, action=args.action)
    with (capture / "result.json").open("x", encoding="utf-8") as f:
        json.dump(record, f, indent=2)
    print(json.dumps(record))
    print((capture / "stdout.txt").read_text(encoding="utf-8"))
    if record["uncertain"]:
        print("Uncertain lifecycle result: observe current state; do not repeat start.")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
