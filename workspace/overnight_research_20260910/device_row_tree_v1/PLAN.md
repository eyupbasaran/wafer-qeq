# Fixed real-row FP32 arithmetic replay

Root-selected next bounded gate, 2026-09-10. Purpose: determine whether explicit
CSL FP32 product-then-add instructions reproduce the successful host checkpoint
tree on four prespecified real source rows. It does not qualify native2D
association, communication, global stopping, fullHq, a solver or performance.

Inputs are the exact canonical H32 archive from resident_fp32_stopping_v1's
solver-only bundle and its audited first returned pairwise q at update58.
Use last_q/post-checkpoint q_after, never q_before. Independent actual audit
resultc1d3484010d25e7fccba2630f8765ef13edd7bd561f1e235e925aca7c54094fe
and batchb644e1de8ca857af2448fb0e2fa18bcf0727cbfed0b0269fa688542a8a15dbcf
must authenticate this selection. No new solver trajectory or reference input.

Row order is0,1499,2999,then the lowest-index row with greatest stored-nonzero
count among the other rows. This deterministic structural rule is fixed before
reading row error outcomes. Four distinct rows map in this order to PE owner
x+2*y on a2x2 compute rectangle. Exact canonical coefficient order is retained.

Each row uses its own next-power-of-two tree width, at most512. Host fixture
contains512FP32 coefficients and gathered q values per PE, with positive-zero
padding. Actual active count and actual tree width are explicit integer inputs.
The fixed exported buffers are products[512],tree_nodes[1023],prefix[513].
Only the first2*width-1 tree nodes represent the row tree; unused slots are
explicitly written positive zero. Use level-major layout: width leaves first,
then width/2 parents, then successive halved levels, root at2*width-2.
This layout must be independently modeled before launch. No padding to a wider
tree may silently change the CPU-screen association.

One fmain call computes separately rounded FP32 products, then adjacent-pair
tree additions using explicit @fmuls and @fadds or their reviewed equivalent.
No expression may invite a fused multiply-add. A declared sequential control
adds these same separately rounded products from initial+0 in canonical order,
with all512prefix steps exported; extra paddedzero steps are explicit. This
control is not assumed bit-identical to SciPy's CSR implementation. Compare
its actual endpoint to SciPy separately in host evidence, without requiring
unproved equality.

One compile and one runtime session execute exactly two identical epochs with
the same frozen input. Before each epoch poison every output buffer through
the verified host interface, then ensure every expected active/padded/output
word is overwritten with its correct bit pattern. Export epoch/active-count/
width/status and input echoes. The independent oracle checks every product,
tree node, sequential prefix and metadata word on all4PE. Exact bits are the
gate, including zero padding. A mismatch or incomplete output ends this branch;
no correction/retry or third epoch is included.

Use the qualified tiny4PE memcpy/host transport conventions and frozen SDK
container. No new library installation, timer/performance sampling, global
allreduce, nativeSpMV invocation, molecular-dynamics or fullsolver run. SDK
SdkRuntime is used only to invoke this explicitly bounded arithmetic replay. Inspect
compile ELF staticends/architecture/inventory with the existing qualified gate;
the2048B one-row arithmetic scratch estimate is not fullkernel memory or a
nativecoallocation guarantee. Report observed finite/subnormal input/product
coverage; do not claim subnormal behavior unless the fixed values exercise it.

Root owns one SSH connection to ubuntu@13.48.56.68 using crbrs.pem, strict host
checking,ConnectionAttempts=1,no preliminary connection or automaticretry.
Use one fresh remote namespace /home/ubuntu/qeq-device-row-tree-20260910-v1.
Preserve all old and new evidence. No cleanup, oldsealedcampaign, physicalchip,
cloudresource change, VMstop or external sharing.

Before packaging: root reads complete new sources and fixture/model rules;
independent synthetic tests cover widths1/2/nonpower rows/max512, allnodes/
prefixpadding, poison/reset, duplicate/missing rows, exact source pins, nooracle
selection, metadataidentity, deviceABI and transportfailure/no-retry behavior.
Compile limit120s; runtime120s; outerrunner330s plus30sTERM/10sKILL;SSH450s.
Root clips/declines launch if these bounds would extend past04:45UTC.
Do not start after04:30UTC. Stream/retrieve bounded log/raw/ELF evidence using
the alreadyreviewed custody protocol. A timeout is not a numerical result.

Success justifies the feasibility of explicit complete-row arithmetic on these
four fixed inputs. The successful CPU solver's full3000-row checkpoint and
preferred native2D partialrow association remain distinct unqualified device
questions. No newmethod/chemistry/speedup claim follows from this test.
