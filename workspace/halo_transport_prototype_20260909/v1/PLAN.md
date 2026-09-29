# Paired-FP32 halo communication prototype

User continuation after the memory audit. Preserve old namespaces and versions.
This namespace contains a bounded correctness prototype, not an optimization
campaign or a complete water3000 solver.

1. Specify destination-slot tagged full-FP32 paired messages, explicit ownership,
   CSR remapping, receive completeness, epoch checks and buffer liveness.
2. Implement and test a host packet/halo model on a 12-row, four-owner fixture
   (three rows per owner), including repeated remote uses and malformed messages.
   Validate the saved exact-water three-row subscription lists as a host-only
   mapping exercise. No new PCG/MD solve or numerical-method sweep.
3. Inspect and authenticate the current installed SDK message-passing API and
   compiler/runtime paths. If VM is needed, notify the user before connection.
4. Prepare one tiny 2x2-PE compiler/simulator test: multiple epochs, exact bitwise
   payload checks, complete arrival counts, source/destination state capture and
   intended scalar reduction resources. A staged correctness schedule is not a
   scalable/performance-qualified halo schedule.
5. Review source/packing/resource interactions before a bounded launch. Fresh
   remote namespace, one compile and at most one runtime session if compile and
   resource gates pass, bounded wall time; no automatic retry. Preserve failures.
6. Report the actual result and unresolved gates. If the VM is off or the SDK
   feature is unavailable, finish useful local work and state the exact blocker.

No physical hardware, old sealed Run002/Run003 wrappers, production input changes,
cleanup, new trajectory, timing/speedup claim or deferred48-hour campaign.
