# Accurate-control replication: actual closure

**PASS.** Policy 0 runtime v2 joins the frozen numerical acceptance result and
actual outer custody. Its observed numerical, status and device-clock words
reproduce the first policy-0 run exactly. This establishes repeatability for
these two runs of the same frozen CHO105 case; it adds no speedup or scale claim.

| Evidence | SHA-256 |
| --- | --- |
| Complete runtime receipt, 191 listed files | `e324b1fcd947cab7ed1a26cbccbc63dd60e3e4a5559ca1a2a279e767b487dc1f` |
| Frozen audit, `replicate-allcomp-v1.json` | `c99c48f07f3e47dea2383a3c756d9347519bc6257d7c6d93bd026394aa728c6f` |
| Actual ACK | `f623a750ca0241a715884f557eed2eb8496063c74a0319e3f23d09bf8998641d` |
| Runtime process record | `8f58dcfb8ba4e3e9aff597a44561e6cf4356e85173d5edd08446ebd9945f5133` |
| Terminal simulator log | `1ac26c1bbf01c11abb4812cf76c747f7c72d88cdaa92d75e31b4765de535cdde` |

The v1 and v2 preparation manifests have identical `files` inventories and
identities; only job and remote namespace differ. Every retrieved original
payload file and every receipt-listed file was hashed. The returned tree is
exactly the receipt inventory plus the receipt, without links.

Actual operation/process records show one policy-0 native session, no compiler,
no retry or cleanup, return code 0 and known termination. No descendants,
cutoffs, monitor/spawn errors, intervention or fatal record are reported.
The pinned fatal scanner independently finds no matching terminal fatal record;
the trace inventory is empty. Distinct bootstrap/supervisor/runtime PIDs
55012/55013/55014 and ordered start ticks join the exact launch response.
Launch, retrieval and ACK sources, intents, commands and successful
one-process transport records agree. ACK stdout equals its result and confirms
this exact receipt with all jobs received and shutdown unarmed at that ACK.

The read-only ELF recheck matches the recorded result: 49 preserved original
images and the three declared SDK-generated auxiliaries. The actual local
auditor command and stdout bind the frozen auditor, admission, prospective
binding, retrieved three-file fixture and actual capture hashes. Its all35
arithmetic census is `[0,51,1,1,0,51,1,0]`.

## Word-level comparison against policy-0 v1

| Compared readbacks | Count | Different fields/files | Different words |
| --- | ---: | ---: | ---: |
| Aggregate logical arrays | 85 arrays, 66,080 words | 0 | 0 |
| Complete raw widened uint32 wires | 85 files, 66,080 words | 0 | 0 |

Both key sets, array shapes and dtypes agree. Comparison includes initial and
terminal static/dynamic exports, timestamp words and every raw uint16 upper
half. Differences were configured to be reported rather than rejected; none
were observed. Host custody timestamps and wall durations were not treated as
device readback words and are not asserted identical.

The replicate again completes in **48 updates, 51 H applications and
3,714,513 root cycles**, with identical endpoint metrics. Host duration is
489.014301 seconds versus 487.031205 seconds in the first run. That difference
is simulator/orchestration time, not a change in device-cycle performance.

This verification does not alter the existing 5.8279% selective result or the
predeclared 10% prioritization threshold. The selective replication needs its
own independent closure. No threshold, timing scope, input or source changed.

Review work was local and read-only except for this new note. No native run,
network action, numerical audit rerun or reference load/recomputation occurred.
