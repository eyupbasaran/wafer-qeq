# Accepted 3000-row cold QEq simulator solve — 29 September 2026

One complete, cold-start, frozen ABI27 dense-exchange solve now passes the
unchanged independent endpoint gates, with the complete native simulator
archive, source/build binding, clean termination and exact receipt ACK joined.
This is a feasibility/correctness milestone, not a demonstrated speedup or a
publication-quality comparative result. Physical WSE hardware was not used.

## Result and fixed gates

The original frame997 water3000 problem has 3000 rows, 1,259,670 nonzeros and
40x25 owners with three rows each. Dense exchange describes vector transport;
the matrix remains CSR. This was one simulator session, one cold start, one
method-input upload, no runtime compilation, no restart of the external job,
and no reference-solution upload.

| Independent endpoint check | Observed | Frozen limit | Result |
| --- | ---: | ---: | --- |
| Original-H32 projected relative residual | 3.675046815132618e-7 | 1e-6 | PASS |
| Maximum absolute charge error against preserved FP64 reference | 3.9601988532922405e-7 | 1e-6 | PASS |
| Scaled neutrality | 5.884727708241788e-10 | 2^-24 = 5.960464477539063e-8 | PASS |

Native online eta was 3.934254095838696e-7, below the unchanged 5e-7 target.
Terminal reason1 and all-owner clean ledgers were independently checked.
The solve used 52 updates, 5 true-residual checks, 57 H products, 4 internal
residual-replacement restarts, 622 pilot SUMs, 116 operator agreements,
495 divisions and 58 square roots. An internal numerical restart is not an
external retry or a new launch.

All 3000 first-Hp words replay exactly from the captured first p, and all 3000
final-Hq words replay exactly from the captured final q under frozen Neumaier
arithmetic. The auditor used the authenticated original H32 and preserved
reference; it did not rerun the solver or regenerate the reference.

## Measured timing — precise scope

The frozen common-root timestamp bracket is **26,029,679 simulator cycles**
(start3783, end26033462). It starts at the root before the initial BOOT
broadcast, after the initial BOOT reduction. It includes cold setup, solver
work and the final terminal MAX reduction, and stops before the terminal
broadcast. It is not a host-to-return or fully completed terminal-tail latency.

The separate post-setup pilot bracket is25,938,439cycles (95339 to26033778).
Its endpoint occurs316cycles after the common-root endpoint, after the terminal
broadcast and root consensus/status handling, before QFP9 and stream unblock.
These are different recorded boundaries; do not silently substitute one for
the other or claim the common bracket includes the entire terminal tail.

Runtime orchestration took54,461.874154358986seconds (about15h07m42s), including
host setup/readback/stop. This is not device performance. The prior roughly
13-hour,57-H illustration was not a measured duration or a guarantee; the
measured orchestration duration is reported here without revising history.

## Preservation and acceptance chain

Job: `qeq-denseabi27-20260928-longrun-v1`.
Instance: `i-05427334d0e0bf830`; boot:
`f8e6ec29-0289-483e-b26e-de0fb325fd54`.

The terminal state was observed at11:21UTC. The frozen collector returned
`PASS_COMPLETE_RUNTIME_RETRIEVAL`,2108 retained files, returncode0 and known
termination. It retained the original source/build/input package and the full
28-transfer raw output session. No simulator fatal condition or timeout was
reported. The complete evidence archive is59,443,295bytes. Receipt:
`43116ec3763dd873d7936612f9e26c0985befdfe1136a49c79d1121c2ae12459`.

The frozen ACK verifier passed. The one actual ACK returned
`PASS_EXACT_RECEIPT_ACKNOWLEDGED`, alljobsreceived=true, remote evidence
unmodified, shutdown_requested=false and deadline_uptime=null. No scientific
process was launched during collection, audit or acknowledgement.

The numerical audit ran once in a bounded local process (1.182784s, exit0).
The separate local evidence join ran once (0.235823s, exit0). It applies the
unchanged classifier, verifies the saved session/audit join and binds the
actual audit process, receipt, retrieval and ACK. Its scoped release status is
`PASS_INDEPENDENT_3000_ROW_COLD_SOLVE_ENDPOINT_WITH_CUSTODY`.
The original auditor's pending-custody fields remain preserved unmodified;
outer evidence is supplied by the separate join, not by rewriting those fields.

The independent local release reviewer found no scoped-acceptance blocker,
rehashed all2108receipt entries without mismatch, joined all2056original package
entries and reconstructed the actual ACK source from its pinned producer.
See `INDEPENDENT_RELEASE_REVIEW_V1.md`, SHA256
`5d12f1f4cd4e9d4123cf41512cd3fa73aaca63f50ab335fd4541e96ea275ea6a`.
That review independently confirms the precise timing exclusions above.

Important local evidence (relative to this report):

- `capture-v1/stdout.txt`: full frozen numerical audit,
  SHA256 `7c8f96ac5f3dc6f770373039332067c2e0ef2f4bcccd374234e0ff741393dbeb`.
- `capture-v1/result.json`: actual audit process,
  SHA256 `5661667900d109bd149482dce9479ea202b570163539502a7dab13f3916241c8`.
- `audit_once.py`: one-shot audit producer,
  SHA256 `28527ba639c2063428911e07cfd243e3f93d8041a0ba20df6b622fe5888f9afc`.
- `join_once.py`: local custody/numerical join producer,
  SHA256 `effbb4e8d0765dcf50544c66e00868e6a2db78326b956b4ead1c855ca36ad507`.
- `join-capture-v1/stdout.txt`: scoped release join,
  SHA256 `c5978088d98e4bb57b470641548743ec892800c29a84c08fdf3518313f01ed52`.
- `join-capture-v1/result.json`: actual join process,
  SHA256 `0dc225fbe13c5c4c0e67fd7d9cc80ad06facefcda5b24b4829232cdef4e7d209`.
- `../qeq-denseabi27-20260928-longrun-v1/retrieval-v1/`: complete archive,
  transport, receipt and retained source/build/output files.
- `../qeq-denseabi27-20260928-longrun-v1/acknowledgement-v1/result.json`:
  SHA256 `5310bd2e15c74f81407d06a3ae73052a9d630d45e7ce453aad4f656c6aa0969d`.

## Limits and publication gaps

This is one accepted full-size run, not a replicated full-size comparison.
There is still no matched accepted full solve from the strongest feasible
accurate SDK-derived control. The preserved accurate SDK parallel-Neumaier
two-H control remains faster:715586cycles versus792997custom dense and
887739custom sparse. These operator measurements must not be divided into or
extrapolated against this full-solve bracket to manufacture a speedup.

The separate replicated CHO105 saving of5.8279percent against the best
preserved accurate control remains case-specific and does not generalize this
full-size result. A publication-quality contribution is still unestablished.

The frozen audit does not certify every intermediate H, the entire iteration
trajectory, bitwise charge projection, division/sqrt accuracy independently,
actual ELF dynamic-symbol-address mapping, or complete runtime CSR-tail
persistence. Final gradient replay is conditioned on captured division words.
Full compiled initializers were checked through admission; runtime static
readback remains the fixed prefix/full-rowptr/tag contract. No gate was relaxed
and no readback or timing boundary was expanded after seeing the result.

The remaining authorized window ends29September14:00UTC (17:00Istanbul).
The local fair-control feasibility review is now complete: **NO-GO for another
complete accurate full-size control run in this window**. Neither preserved
SDK resident compile retained a runnable ELF; no admitted full controller or
evidence-backed full completion bound fits the remaining time. At11:33:01UTC
the reviewed runtime-plus-overheads envelope allowed at most7183seconds of
runtime, before accounting for any new integration/compilation/admission.
This scheduling ceiling is not a proposed reduced scientific cap or proof of
an SDK runtime lower bound. A shorter operator repeat would not close the gap.
See `CONTROL_COMPARISON_FEASIBILITY_V1.md`, SHA256
`ada010ba4002008c0ab2f2f50888ed8fefd7328f5d2df01f580870659c2c13fa`.

Do not repeat the completed long run. Admit another scientific operation only
if its complete established bounds plus evidence retrieval fit that deadline.
Keep the VM running with shutdown unarmed during the window. At its end, start
no science, preserve remaining evidence and close/pause the heartbeat as
requested; no later window is authorized.
