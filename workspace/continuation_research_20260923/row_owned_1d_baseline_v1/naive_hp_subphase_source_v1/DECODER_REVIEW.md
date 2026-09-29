# MEMCPY16 decoding and preview preservation

The existing qualified 1D runtime contract decodes the low 16 bits of every
widened uint32 wire element and retains the complete wire in the raw archive.
The profiling decoder now uses exactly that policy. The pinned evidence does
not establish that upper bits must be zero. Both preserved standalone q55
`final_time_words.npz` captures currently have zero upper halves; this observation
does not define a stricter ABI. Synthetic tests now include arbitrary upper-half
padding and still reject the wrong dtype or rectangle size.

The original reviewed CSL preview and its manifest remain unchanged. The complete
candidate adds the decoder identity and passing updated source tests. Raw wire
must remain available for the independent session audit.

The first eight local stamps deliberately move TSC enable before matrix/input
validation. Their cost and control perturbation are unmeasured. This source can
support an instrumented input-specific breakdown, not an uninstrumented speedup.
The output oracle must be forward-naive FP32; the earlier Neumaier q55 output
hash is not an admissible expected output.
