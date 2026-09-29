# Independent narrow correction review

The complete V1/V2 `partition_case.py` diff contains only the traceback import, exact RuntimeError class/message handling at the deliberate `Options._get(40)` boundary probe, and traceback preservation in the two existing failure handlers. `partition_common.py`, the graph, software pins, six cases, options and scientific call path are unchanged.

The new handler cannot swallow an exception from `_get(0..39)`, option construction, software authentication, graph validation or `part_graph`. The exact unknown-exception message is accepted only for an object whose type is precisely RuntimeError. Different messages, subclasses and other exception classes remain failures. The existing ValueError boundary contract remains accepted.

All 13 fake qualification tests and their passing result were read. They include the narrow accepted case, wrong classes/messages, a valid-index exception, missing bounds exception, changed defaults/signature/version, preflight no-call preservation, body failure/no retry, and exact source-delta confinement. They do not import the real wheel or establish a successful real API qualification.

No concrete blocker was found in this correction. The V1 capture did not include a traceback, so the exact V1 failing source line remains inferred. The tagged C++ wrapper's pointer throw explains why the boundary probe can yield the observed generic RuntimeError; this is not direct evidence of the actual V1 program counter. V1 failure evidence remains intact.

- Corrected case SHA-256: `d8f46429a4ae953eaf6885e64000783cc45d57f672f6d5255f9fce3e7826bf15`.
- Unchanged common SHA-256: `8c958b0f5a54ed712da3893ee9a95a6f288183a3139e9403d07af5cf1ea771ea`.
- Reviewed fake-test source SHA-256: `58e0f922d2ac7647cf5556c8175abc23bc8e6ffca8d56927791404e7a8f208ab`.

No remote action, real METIS call or numerical solver run was performed by this review.
