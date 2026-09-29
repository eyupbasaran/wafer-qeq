# Manual second read-only collection

The first `--wait-seconds 20` collection ended normally with no closed receipt yet. That says nothing about the native operation's success or failure. Its source and failed capture remain unchanged.

`collect_once.py` pins the actual launcher/lifecycle/collector and the failed capture. It reuses the exact collection function with only `retrieval-v1` changed to the fresh `retrieval-v2` capture leaf. The original complete-return verifier and launch-intent join are unchanged. It refuses existing partial/complete local delivery and does not launch the SDK, retry automatically, acknowledge the guard, stop the VM, or write remotely.

Root-only commands after review:

```
python -B collect_once.py --review
python -B collect_once.py --progress-read-only
python -B collect_once.py --collect-read-only --wait-seconds 60
```

Progress retains the collector's existing 8 KiB, newline-complete stderr record, including packing `case_begin`/`case_complete` lines otherwise filtered out. It does not add another read or change the bounded parser. The inherited fresh `progress-vN` leaf is used; collection always uses exactly `retrieval-v2`. No command above was run remotely during source preparation or tests.
