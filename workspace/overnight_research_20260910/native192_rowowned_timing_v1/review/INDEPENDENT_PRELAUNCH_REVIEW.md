# Independent prelaunch review

No concrete source or host-gate blocker was found in the reviewed version. This is a source-level and fake-runtime verdict; compilation, static allocation and actual completion remain required gates.

## Source identities

- Driver: `5bea3c5262504c5461d9a081cb3e0fc30b5e3e6262300b85ca40270ea34de921`.
- Runner: `e58e912cca68190c9eb624d1eeea43f1486ab133fd865282c922d5c6374fbab1`.
- Launcher: `1f744a4534fc9d4d327aa9e2c193ebeef93ded7723be18194c2b40c7dc97a273`.
- Enclosing kernel: `42dcde8d9acc8c38456f7a24f25e8bd43fc39f5e4ccac6c377762b0c1ee59f6e`.
- Layout: `0c864ada0edb031e621f4b3943c1565853c6cdbc2dcda12aebc2fa037255fe93`.
- Adapted collective PE: `9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3`.
- Native row-scratch PE remains `c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3`.

## Host and orchestration

The complete driver, sibling's eight-group fake-runtime suite and numerical-identity script were read. A fresh independent adaptation of the prior host-gate suite plus four new ABI/delta groups passed **16 tests** under `independent-host-review-v1/`. The new tests cover signed/wrong-width/missing output fields, owner/lane mapping, unchanged native numerical gates, all wrapper lanes, finite/normal output and 48-bit clock checks, exact compiled parameters, one-process/no-retry transport and command gates, timeout/log/trace limits, outer termination and descendant/census failures. These are synthetic process mocks; they did not invoke SSH, a compiler or SDK.

The host uploads canonical row-owned bits and never uploads `x_tx_buf`. The two authenticated input layouts are cross-checked as an exact square transpose. Native input, row input before/after, packet tags and payload bits, complete status lanes, collective receipts, matrix custody and repeated numerical outputs are checked. All six epochs require **121 raw records / 92,096 words / 149 operations / 306 host-stage receipts**. The last two counts are covered by the sibling's complete-session mock; the fresh review independently recomputed the raw-record/word inventory.

Runner text differs from the preserved native resident control only by namespace and success-status strings. Launcher AST differs only by remote namespace and scope text. The exact 180-second compile and 480-second runtime caps, fresh namespace, one conditional runtime, existing resource preflight, reaping, no-trace/log limits, deadline margins and bounded retrieval are preserved. The ELF gate is byte-identical. The fixture and exact dyadic acceptance contract are unchanged.

## Device and lifecycle

The complete enclosing kernel/layout, exact collective delta and enclosing collective entry/completion paths were read. The source implements the approved fixed 8-by-8 mapping: `(x,y)` sends one immutable three-word row vector to `(y,x)`; eight diagonal owners copy locally. Each of two phases has 28 sources and 28 sinks with disjoint roles. There are no self or empty MP operations. The fixed four-word packet contains epoch/source tag plus three unchanged FP32 words. The SDK header is separate and its receive API has no capacity argument; this test relies on the authenticated four-word sender and makes no arbitrary overlength safety claim.

Every PE performs `mp.init()` and then participates in the measured INIT collective before any send or receive. Mode zero executes reset/INIT and leaves native input/output and received-packet poison intact. An off-diagonal PE completes one MP operation per phase before entering its phase collective. Phase one drains even after phase-zero data errors; the final shared error sum controls native entry uniformly. Raw received words remain available for host validation. Native input uses a separate buffer, so the phase-zero receiver's later send cannot accidentally forward overwritten input.

The collective's only algorithm-adjacent change is the explicit completion hook at the top of its existing task22, nested under `cur_state == STATE_DONE`. An armed transpose operation sets its role and wrapper phase before the potentially blocking SDK header step. MP completion changes wrapper phase before starting the next collective and returns `true`, preventing fallthrough into the stale collective callback. Ordinary collective entry leaves the hook inactive. The existing callback remains the final state-completion source action. No separate task21 binding was introduced; installed memcpy owns that task. The MP queue2/output7, bank14 colors14–18, existing collective and native resources have the reviewed disjoint fixed assignment. MP, collective and native local asynchronous lifetimes are sequential; automatic DSR allocation and total code/import memory still require compilation.

Only existing READY and DONE root-clock hooks read timestamps; INIT and phase collectives skip those hooks. Consequently the new measured interval includes MP initialization, INIT, both transpose phases, phase collectives and the extra dispatcher path. It cannot be interpreted as a pure native kernel interval or as an isolated transpose time by subtracting separately compiled controls. This review makes no speedup, full-solver, scaling, physical-device or publication-novelty claim.
