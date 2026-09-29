# Owner-side gradient fusion: modest host-model effect

The sole fixed screen completed36 outputs in3.59 seconds. Four tiny synthetic tests passed. All original source cases, gates and outputs are preserved; no native operation was run.

| Gradient path | Maximum normalized projected-gradient error | q55 host FP64 residual proxy |
| --- | ---: | ---: |
| Round Hq, then add chi in FP32 | 2.7745533e-7 | 4.1951885e-7 |
| Seed owner accumulator with chi | 2.7223451e-7 | 4.1699103e-7 |
| Seed with FP32-centered chi | 2.6525127e-7 | 4.1066966e-7 |

The q55 proxy is identical across the four tested grouping combinations within each arm. The best change lowers this proxy by about2.1%; this is too small to prioritize a new native kernel branch ahead of matched cost and full-solver integration. It is a retained feasibility result, not a significant performance gain.

The centered-chi arm uses only the input chi mean, never an oracle scalar. Its componentwise FP32 centering errors are included because every arm is checked against the same FP64 P(H32q + original chi). Independent source review confirmed this comparison.

The unfused baseline here adds chi in FP32. The earlier native q55 operator audit used FP64 chi addition for its proxy. Compare arms within this screen; do not substitute these numbers into the earlier native product table as equivalent measurements. None includes actual device projection/norm arithmetic or proves solver acceptance.
