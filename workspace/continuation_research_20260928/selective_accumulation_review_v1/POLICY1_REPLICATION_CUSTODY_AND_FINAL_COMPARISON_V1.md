# Selective replication: actual closure and paired result

**PASS.** Policy 1 runtime v2 joins the frozen numerical acceptance result and
actual outer custody. All captured device words reproduce policy-1 v1 exactly.
Both frozen ABI30 policies now have two independently accepted, matching runs
of this CHO105 case. The supported gain remains modest and case-specific.

| Evidence | SHA-256 |
| --- | --- |
| Complete runtime receipt, 191 listed files | `e35e0fdacb56a043a71e74076c95e62fbd333cbf44ce8838369b86200652f1ee` |
| Frozen audit, `replicate-selective-v1.json` | `1f8f528e39186305e4343ccb56bd061dd3926f35a9a0a74114f0718e3491e975` |
| Actual ACK | `ee36af539058ab5d9b23d76f510acb3837efe68590164ef5af2432989e5b484e` |
| Runtime process record | `d0aef06d79da958bdc4c3bac25aa74fa94d9463c10f0a52d14fbb8f4a2027435` |
| Terminal simulator log | `6d6fdd864ab5ee5f3736e9a1bd30901f339458cf5b600c3a3b7da93e966fb33a` |

## Custody closure

The v1 and v2 preparation manifests have identical `files` inventories and
identities; only job and remote namespace differ. Every retrieved payload and
receipt-listed file was hashed. The returned tree is exactly the 191 receipt
entries plus the receipt, without links.

Actual records show one policy-1 native session, no compiler, retry or cleanup,
return code 0 and known termination. No descendants, timeout, trace/simulator/
host-log cutoff, monitor/spawn error, intervention or fatal record is reported.
The pinned fatal scanner independently finds no matching fatal record; the
trace inventory is empty. Distinct bootstrap/supervisor/runtime PIDs
55791/55792/55793 and ordered start ticks join the exact launch response.
Launch, retrieval and ACK sources, intents, commands and successful one-process
transport records agree. ACK stdout equals its result and confirms the exact
receipt, all jobs received and shutdown unarmed at that ACK. This describes
the observed ACK state, not a later unobserved VM state.

The read-only ELF recheck matches the recorded result: 49 preserved original
images and three declared SDK-generated auxiliaries. The actual bounded local
audit command, output and stdout bind the frozen auditor, explicit policy 1,
admission, original prospective binding, retrieved three-file fixture and
actual capture identities. The complete 85-read protocol and all35 arithmetic
census agree; every final census is `[1,55,1,1,51,4,0,0]`.

## Word-level comparison against policy-1 v1

| Compared readbacks | Count | Different fields/files | Different words |
| --- | ---: | ---: | ---: |
| Aggregate logical arrays | 85 arrays, 66,080 words | 0 | 0 |
| Complete raw widened uint32 wires | 85 files, 66,080 words | 0 | 0 |

Key sets, shapes and dtypes agree. The comparison includes initial and terminal
static/dynamic exports, device timestamp words and all raw uint16 upper halves.
Differences were reported rather than used as a rejection rule; none were
observed. Host custody timestamps and wall durations are not asserted identical.

The replicate again completes in 51 updates, 55 H applications, four
checkpoints, three restarts, 602 SUMs and 3,492,173 root cycles. Endpoint metrics
are identical to policy-1 v1: independent true residual 3.874332515118132e-7,
maximum charge error 3.495209736359417e-7, scaled neutrality
4.240431717726903e-9 and online residual 4.2142696088376397e-7.
Host duration is 459.394258 seconds versus 460.320003 seconds in v1; these are
simulator/orchestration durations, not device-cycle measurements.

## Final two-pair conclusion

| Frozen ABI30 policy | First run cycles | Replicate cycles | Updates / H applications |
| --- | ---: | ---: | ---: |
| Accurate accumulation throughout | 3,714,513 | 3,714,513 | 48 / 51 |
| Ordinary Hp, accurate checkpoint Hq | 3,492,173 | 3,492,173 | 51 / 55 |

Both policy-0 runs also match at all 85 aggregate arrays and 85 raw files, as
recorded in `POLICY0_REPLICATION_CUSTODY_REVIEW_V1.md` (SHA-256
`20ba9e9fcb7335c3304b9c66814e223981f50bda13682f706a08b73f2f685660`).
All four ABI30 endpoints passed the unchanged independent requirements.

The selective policy saves 222,340 cycles, a **5.985711% cycle reduction**
against its common-scaffold accurate control (1.063668x speedup). Against the
best existing accurate ABI29 result of 3,708,288 cycles, it saves 216,115 cycles:
**5.827891% cycle reduction** (1.061886x speedup). That ABI29 comparator still
has only its original run. Full cold-solve cycles include the policy dispatch;
no narrower per-H timing is substituted for the end-to-end comparison.

The replication supports repeatability for this frozen 105-row simulator
problem. It does not establish a confidence interval, cross-system benefit,
3000-row success, physical-hardware performance or a publication-quality
contribution. The gain remains below the predeclared 10% follow-up threshold.
The planned single verification pair is complete; it provides no justification
for extending this selective-run line or changing its numerical requirements.

Review work was local and read-only except for this new note. No numerical
audit rerun, reference load/recomputation, native execution or network action
occurred. Previous evidence and notes remain unchanged.
