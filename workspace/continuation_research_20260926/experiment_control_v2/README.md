# Prospective longer compile bound

The original sparse compilation reached its 600-second bound and was terminated.
This fresh tool version doubles the bound before a new natural-arithmetic
compilation. It does not resume, retry automatically, or modify that attempt.

Only seven numeric source substitutions differ from the frozen v1 execution
tools: compiler 600 to 1200 seconds; supervisor alarm 780 to 1380; outer wait
840 to 1440; and local/remote deadline admission margin 1080 to 1680. Compile
arguments, SDK pins, source/package closure, memory reserve, process custody,
transport, receipt format and explicit ACK remain unchanged. The schema remains
`operator3000-compile-v1`, with the actual `compile_seconds` recorded as 1200.

The unchanged 19:00 UTC deadline is enforced before launch. The source changes
do not assert that 1200 seconds will necessarily suffice. A new timeout remains
a bounded compilation failure, not a scientific result.

`tests-v1` passed all 8 offline tests. The additional test checks exact frozen
v1 hashes and compares each v2 execution file against only the declared
substitutions. No SSH, compiler or SDK runtime was invoked by the tool author.

Use this `control.py` and `acknowledge.py` for the fresh sparse compile-v3
preparation, launch, observation, retrieval and ACK. Preserve the unlaunched
600-second preparation and all earlier results. Root owns remote operations.

Final SHA-256:

- control.py: `0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0`
- bootstrap.py: `3f8bcc8b9627eab2575bad711a46e8b6e7c649bee59d3dfbb6bd4cfad417d246`
- remote_compile.py: `c23a577ad702e1fe783ac156cb1a1d9f2fa46842308d60a994aa384161844386`
- acknowledge.py: `2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2`
