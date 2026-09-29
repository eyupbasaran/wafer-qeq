# Vector-fill one-product runtime

This is the unchanged naive-profile-v3 runtime and numerical audit rebound to
the vector-fill candidate. The source changes only synchronous positive-zero
initialization. The 19 readbacks, q55 words, 1000-PE protocol checks, matrix
prefixes, complete compile-time CSR initializer checks, arithmetic oracle and
eight local clock hooks remain unchanged. No expected product reaches the device.

Preparation requires the actual successful compile receipt and its exact ACK.
The SDK cap remains 2400 seconds (runner 2580, outer 2640, transport 2880), one
session, one H call, no retry, five simulator threads. The detached lifecycle and
disconnect-qualified publisher are unchanged. No controls exist until preparation.

The finalizer requires all 3000 output words to match the independent forward-naive
oracle. An ordinary checkpoint accuracy rejection remains visible and does not
prevent qualification of an arithmetic-equivalent profiling product. This is not
an accepted solver endpoint or proof of every gathered replica.

The original 20% whole-operation decision threshold is unchanged. A reduction of
the fill stage alone is insufficient; this finalizer does not itself claim a
matched speedup. Compare identical clock boundaries only after both readbacks are
qualified. No whole-solver or physical-hardware claim follows from this test.
