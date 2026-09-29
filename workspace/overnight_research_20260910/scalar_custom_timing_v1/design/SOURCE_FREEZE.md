# Source candidate ready for independent review

Device source candidate as of 2026-09-10 00:00 UTC:

| File | SHA-256 |
|---|---|
| device/pe_halo.csl | def78631a6ed62e145a7e9bd371f5205914cee78c4bdc4c5d3163b8d7443e69c |
| device/layout_halo.csl | fde7413ed11f71dc205087a0fcdf33bf848a05e9ccd4b796e44f15ae75fed3de |
| device/third_party/cerebras_allreduce/pe.csl | 46594ffe75f5768b4cfb262e540d0a5c169afc5c0e809fa95366992f12ce7c35 |
| device/third_party/cerebras_allreduce/layout.csl | c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3 |

The two library files are byte-identical to the qualified standalone
timing_wrapper_v2 copies. No additional library edit was made here.

Final local evidence: `model-tests-20260910T000020664462Z/result.json`,
seven grouped tests passed, zero errors/failures. The previous passing
candidate test remains preserved; the only subsequent PE change renamed
global `phase` to `wrapper_phase` to avoid shadowing existing local loops.

The tests independently reconstructed all7,180 scalar coefficient/source
identities from the authenticated full CSR principal slice. They checked
every nonclock output of six abstract epochs, both receive-arrival orders,
all384 exact dyadic source row/RHS oracles and the new common bound, malformed
packets, dispatch guards, dependency copies and array/ABI dimensions. The
frozen corrected host manifest is28a40b540611ad585286c59fddebfb899ba412eb1a482285d87d64fee2b0c986;
arrays SHA0c291438300ad21488e60f321a47d49319909f2d9ce3ca0e984f09ba8a479b2f.

The source declares37 arrays totaling2,884 bytes per PE. Of these, the H2D
arenas occupy1,956 bytes, D2H-visible arrays844 bytes, and private arrays84
bytes. This excludes scalar/pointer/descriptor storage, alignment, imported
MP/allreduce/memcpy state, generated code/routes and stack. No total-memory
fit or stack bound is claimed before compiling all stored ELF images.

Remaining actual gates include the PRECHECK MAX path, repeated MP initialization,
asynchronous callback/teardown handoff between MP and reduction, explicit versus
compiler-managed DSR coexistence, six repeated starts, root-hook timing capture,
all-output numerical correctness and all-PE final acknowledgement. CPU models
cannot prove the blocking-header fabric schedule makes progress. A watchdog
failure must be classified from actual logs; it cannot become a timing result.

No compile, SDK runtime, SSH or physical device was used by this implementation
task. The parent owns any later packaging or launch decision. The ABI and
measurement definition are in `CONTRACT.md`.
