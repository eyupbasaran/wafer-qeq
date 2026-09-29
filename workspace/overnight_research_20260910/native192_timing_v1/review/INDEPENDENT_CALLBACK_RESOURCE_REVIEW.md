# Independent native wrapper review

The complete enclosing kernel/layout and the native SpMV completion path were read. Kernel SHA-256 `967891f73f775dbccbad4fb6a91c7be5d5e849de6bdaeb316000f9cb5f479d0b`; layout `79f4dc6776eff4f1f935f7b7423ee75c0518199661200551f9195379041966d8`. The native compute module remains the qualified rowscratch module, rather than an algorithm change made for timing.

No concrete callback, resource or CSL-type blocker was found in the reviewed fixed geometry. The wrapper uses PRECHECK, READY, body completion and DONE sequentially. Invalid local configuration contributes to the common PRECHECK/READY error decision; a failed PE does not individually unblock while other PEs run the native body. Native post-processing invokes its completion callback after the local north/south arithmetic and west/east reductions finish, as its final source action. The next allreduce therefore receives DSR1 after local native use ends. Allreduce completion similarly hands off as its final callback action.

Native input queues4–7/output queues2–5 and wrapper input queue3/output queue6 are distinct. The wrapper collective uses color7 and local tasks8,9,22,23; native route colors1–6 and its task set are distinct. Local task IDs22/23 do not conflict merely because memcpy uses routable colors22/23: these are different namespaces. Installed WSE3 memcpy and time modules were included in the resource review. Static code/import/stack capacity still requires compilation and ELF inspection.

The host contract must invoke `start`, not the retained legacy `f_spmv` export. That legacy direct export now reaches `native_complete` outside an active wrapper BODY and is not a supported entrypoint for this derivative. The reviewed parent timing contract uses `start` exclusively.

Root timestamps bracket READY and DONE broadcasts using the same qualified library hook convention as the scalar custom control. Preparation, including output poisoning and the native implementation's own initialization, is inside that interval. Native input distribution is already resident in its own layout. No transpose or redistribution cost is measured by this stage; comparison must keep that limitation explicit. Timestamp words use the authenticated SDK API; no independent atomic-read guarantee is asserted.

This review did not compile, launch, obtain timings, establish device fit, or test physical hardware. The next gate is actual fixed-operation evidence with per-call matrix/vector custody, numerical checks, status/clock checks and stored-image inspection.
