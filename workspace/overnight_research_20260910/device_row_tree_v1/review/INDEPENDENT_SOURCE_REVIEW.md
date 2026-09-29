# Independent four-row arithmetic review

The reviewer read the full approved plan, PE source and layout. No concrete prelaunch arithmetic, bounds, ABI or liveness blocker was identified for the fixed valid inputs. Compilation and actual output checks remain required.

Reviewed PE SHA-256: `79189bdfdae8c55f243f345661e8ff068523c1d0a9890f84629b04e402764eaa`.
Reviewed layout SHA-256: `6790e34bf7de68f667c6262512ee5cf65c374b30162afd7a45f56a5bb9d106ec`.

The source clears every output word before each call and tracks both current and cumulative epoch state. Products use an explicit synchronous FP32 multiply into one-element mem1d scratch. The tree and prefix then use a separate FP32 add. No fused multiply-add, timer, native SpMV, allreduce, message-passing library or new local task is introduced.

Width validation requires exactly the row's next power of two. Leaves occupy `[0,width)`; subsequent levels are written consecutively and the root is index `2*width-2`. Maximum tree index is 1022. The prefix starts at positive zero and performs all 512 additions, including padding. All 512 multiplications also execute; this is 2,048 multiplications per four-PE epoch, including padded products. A reported active-coefficient count must not replace this executed count.

The only asynchronous host interaction is the existing memcpy command stream. The kernel finishes its synchronous loops before unblocking. Invalid configuration returns a failure status after reset rather than starting arithmetic. The proposed host fixture must still authenticate row order, positive-zero coefficient/q padding, both epochs and every output word.

## Independent synthetic qualification

`independent_model.py` decodes binary32 to exact rational values and rounds each multiply/add with nearest-ties-to-even, including explicit zero-sign behavior. It does not import the fixture generator or a solver. Its four synthetic test groups passed once: widths 1/2/3/511/512 and every tree/prefix word; a case where declared sequential and tree associations differ; known rounding ties/zero signs; and malformed padding/width/dtype rejection.

The synthetic subnormal tie test qualifies the host oracle implementation only. It does not establish that the eventual four real rows exercise subnormal values, or that device subnormal behavior has been tested.

Test receipt: `model-tests-v1/result.json`. CPU 0.265625 s; outer process wall 0.423167 s. No scientific source input, source fixture generation, compiler, SDK or network was invoked by these tests.

This gate concerns complete-row arithmetic on four fixed input rows. It cannot establish the native 2-D partial-row summation, global stopping reduction, full 3,000-row checkpoint, solver performance or SRAM coallocation.
