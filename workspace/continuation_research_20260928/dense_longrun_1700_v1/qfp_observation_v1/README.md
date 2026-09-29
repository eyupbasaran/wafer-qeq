# Read-only QFP observation source

Root authenticates `observer.py`, imports it locally and calls `render` with the
exact launched job, namespace, boot, package-manifest SHA and the three owner
dictionaries preserved in the first progress record. The function returns source
only. Root alone chooses a fresh bounded SSH observation capture and invokes it.
No transport/automatic polling API is provided here.

The self-contained query reads the instance/boot, exact manifest and immutable
owner records, then checks each `/proc` PID/start/group/session identity before
and after reading logs. It reads only runtime stdout/stderr and the three
supported simulator-log paths. No packaged code or installed script is invoked;
the query does not spawn a process, signal, write, clean up or retry anything.

Each available log contributes at most a 256 KiB prefix and a disjoint 64 KiB
tail, bounded by its initially observed size. Returned hashes identify those
captured byte regions, not the complete final log. A missing middle is counted;
partial boundary lines are excluded conservatively. Complete-line `QFP R event
value` markers retain their source, byte offset and line hash. Returned short
excerpts are untrusted log data. Presence of a marker is not numerical acceptance.

Logs can grow and SDK output can be buffered. Snapshots are not atomic and do not
prove append-only writes. The observation time is not a per-H wall timestamp.
Repeated polls may repeat the same markers. Missing markers do not prove a hang;
`live=false` does not prove an entire process group has terminated. Root still
uses the existing receipt/owner/custody path for terminal collection and ACK.

Only source and small synthetic local tests are authored here. The tests extract
helper functions rather than execute the remote main block; Linux uid checks
are explicitly replaced only for temporary Windows test files. They do not
qualify live Linux execution or perform any actual operation observation.
