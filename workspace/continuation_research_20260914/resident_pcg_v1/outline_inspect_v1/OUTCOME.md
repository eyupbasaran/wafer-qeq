# pilot_inspect outlining saves code; linking still fails

The user authorized the prepared single compile and then VM shutdown. The
unchanged reviewed launcher ran once with one SSH connection and one compiler
invocation. No simulator, scientific runtime, retry or cleanup was performed.

## Measured result

Compared with the original paired pilot, the four inspected objects have lower
allocated code storage. Initialized data, BSS and every canonical static object
name/section/size remain unchanged.

| Owner | Original .text bytes | New .text bytes | Net allocated saving | New raw allocated total |
| --- | ---: | ---: | ---: | ---: |
| 0 | 39,784 | 35,984 | 3,800 B | 54,018 B |
| 41 | 41,448 | 37,648 | 3,800 B | 55,754 B |
| 519 | 41,700 | 37,900 | 3,800 B | 56,026 B |
| 999 | 41,492 | 37,396 | 4,096 B | 55,458 B |

These are relocatable-object measurements. Raw allocated totals are not final
linked endpoints or exact overflow counts. The compiler returned1 after83.235s
because of PE-memory linking errors. Nineteen partial linked images were
returned; all were stubs, with no selected full-kernel executable image.
The linked static-reserve gate was therefore not run.

The 128-byte stack buffer,2-byte stack marker and two240-byte communication
scratch buffers have unchanged static sizes. Dynamic call-stack demand and
compiled f32 argument/return behavior remain unqualified.

## Interpretation

All four owners exceed the preregistered2,048-byte net-saving threshold for
continuing an otherwise failed-link hypothesis. This is a materially larger
code-size change than the earlier pilot_reduce experiment, which saved only
0--196bytes. It is useful implementation progress. The program still does not
fit, and there is no solver, numerical-correctness, runtime or speedup result.
This alone provides no research-novelty or paper-ready claim.

The new pilot_inspect function occupies100bytes. barrier_done shrank by
2,028/2,028/2,024/2,508bytes for owners0/41/519/999. Other compiler decisions also
changed: pilot_b_times_r, pilot_div and pilot_dot no longer have separate emitted
function symbols; a44-byte pilot_sub symbol appears. These are symbol-layout
observations, not proof that their computations were removed. The single source
annotation affected several compiled function boundaries, so the net saving
must not be described as an exact count of eliminated validation copies.

Keep this candidate for further scoped memory investigation. Do not silently
promote it to the scientific baseline, accumulate the ineffective pilot_reduce
flag, or launch further experiments automatically. Full-grid fit, stack/resource
behavior and unchanged numerical/protocol outcomes remain separate gates.

## Evidence and custody

All1,053 returned files were verified, including all1,019 packaged inputs. The
four objects have complete payload-authenticated owner coverage and matching
raw matrix coefficients. The compiler was observed terminated without timeout,
forced termination or surviving process-group descendants. Its stderr includes
`Failed to terminate linker worker processes`; this message was not used as a
termination proof. A later global process census found no live compiler, linker
(including ld.lld), container or simulator before acknowledgment and shutdown.

The retrieval receipt is
`0bf05dc5b13b72827cdbf921483dc2e6a112324137982ef818d97d2e2a91644d`.
Total experiment transport time was100.078seconds, not a device-performance
measurement. Independent local custody and memory review reproduced the result.

The unchanged object analyzer ran locally under a120-second bound and finished
in0.235seconds. Its output is
`../memory_probe_v1/outline-inspect-object-audit-v1/result.json`, SHA-256
`bde6e9bd332851a84eef333c0c3b813398ad2168ad31bb44eb2493a24850edfa`.
Matrix relocation write safety and post-link coefficient identity remain
unverified; source/payload identity is not a replacement for those checks.

## VM shutdown completed

After both custody reviews, an acknowledgment-only connection marked exactly
`resident-outline-inspect-compile-v1-20260914` as received using the verified
receipt. Every other ledger entry remained unchanged. No live compiler/linker
or simulator was found. The acknowledgment's own Python process temporarily
kept the guard blocked; the separate controller checked again after it exited.

The existing pinned controller then passed its account/instance, Stop-setting,
host-key, guard and idle-work checks and sent one EC2 Stop request. Its final
AWS observation was instance `i-05427334d0e0bf830`, region `eu-north-1`, state
`stopped`, public IP null, desired_state_reached true. No force-stop, terminate
or retry was used. The experiment's one-connection scope was unchanged; result
acknowledgment and the guard-checked shutdown were separate lifecycle actions
authorized by the user's new shutdown request.

All source versions and experiment evidence remain preserved. No further VM
work is running, and no new experiment has been launched.
