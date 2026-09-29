# First one-clock wrapper qualification

Prepared2026-09-09 23:08UTC. One fresh2x2 compile, conditional one simulator
session, threeepochs with0/16/0additions. SeeSEMANTICS.md for exact boundaries,
sourcepins, resourceledger and copy/loop-control baseline interpretation.

Root reviewed complete newPE/layout/hostdriver, the copiedallreduce diff,
state-machine callbackhandoff, timestamp API and inheritedrunner/launcher.
One concrete prelaunchissue was fixed: compiler out.json parameter values
arecanonicalstrings, notintegers. A negative test now covers thatactualABI.

Localtests9driver/source-control checks and19orchestration/watchdog checks
passed. These are hosttests; no simulator result is claimed from them.
Compilerparameterswidth2,height2; fabric9x4offset4,1;onechannel.
Compile120s, runtime120s, bootstrap360s, SSH480s, retrievalalarm90s;
absolute05:00UTCdeadline. AllstoredELFs staticallycheckedbeforeconditionalruntime.
No cleanup, oldnamespace mutation, physicalchip, SpMV/fullsolveror speedupclaim.

Acceptance requires allfourPEs everyepoch: exactstatus/epoch/callbackcounts,
zero cumulativeerrors, exactallreducecontributions, exactobservableworkoutput,
root-only48bittimestamps andstrictlypositivesameclockinterval. Retainall18
rawfieldcaptures andall3intervals. A runtimefailurepreservescompletedcaptures;
raisedD2Herrorspreserveincompletebufferandstopremainingepochs.

Sources usepotentiallycompatible nativequeue/taskIDs, butthenumericalkernel
isnotimportedhere. Actualresourcecompositionandnumericalcompletionwitha
realSpMVremainlatergates. Noop/copyintervalmustnotbenaivelysubtractedfrom
a kernel interval asan exactdecomposition.
