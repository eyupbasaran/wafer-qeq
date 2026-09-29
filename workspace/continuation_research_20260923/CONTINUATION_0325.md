# Continuation state, 23 September, approximately03:25 Istanbul

The persistent publication-oriented goal is active and unachieved. Keep the VM
on. The deadline clarification (23 versus24 September10:00) has no answer yet.

## Sole active remote operation

Poll **exec73226**. It is the compensated q55 runtime, registered and producing
minute-scale RUNTIME_PROGRESS lines on the existing SSH capture. No numerical
output yet; do not duplicate the launch or open an observational SSH connection.

`compensated_checkpoint_screen_v1/runtime_control_v1` contains the frozen helper
set. Runtime5400s, runner5580s, outer5640s, transport5880s, overalldeadline6300s.
The VM is ubuntu@13.60.34.91. No lifecycle change is authorized during this window.

- preparationSHA c9e52c760fa034b548ac4767c51a63ac418dc0e51833e789714e32f3906937ad
- launchSHA7379fd216229d40b61086b24ec841959e522347f388bbeb6fcfe0e02f6dd0b0c
- remoteSHA95bddfb8d11e83251770e7a58c1ce34abb499f7be912dc7ca6c66d71b4e9cc09
- ackSHA8ee01aae051fea39a51c873db72bf6ac4802b4663459ed32743ecf2faa7c81b3

Read small runtime-v1/result.json when complete. Do not print the entire stdout
because its final EVIDENCE line can be very large. Filter out EVIDENCE and keep
the last few lines for progress. A completed retrieval needs the exact receipt
ACK followed by cancellation of the guard shutdown timer. Helpers accept
`--receipt-sha256 SHA --review`, then `--acknowledge-approved` instead of review.
Successful readback plus ACK can then use `../finalize.py` for independent
protocol and numerical evaluation. A timeout must be preserved and acknowledged,
without labelling an absent output a numerical failure.

The preceding full compile succeeded, maxstaticend39424 on1000computeimages;
receipt3f20bb82e02437a1fb3256cd5c3c1fa2ab8c325357431aecef40a47d4f00e652
is fully acknowledged and shutdown is disabled. No compilation is currently live.

## New verified solver-level result

`single_pass_inner_v1/RESULT.md` records the completed frame997 CPU ablation.
Only inner search and residual projection counts change2→1. Same55updates,
6checkpoints,61Hproducts,5restarts; scalar reductions596→486 (-18.4564%).
Independent final residual3.1612108744380543e-7, maxchargeerror2.768105957784428e-7,
scaledneutrality4.261354493215963e-10 all pass unchanged gates. This is CPU
operation-count progress on one frame, not measured native speed or novelty.

The sole source case and independent saved-result audit both completed once.
Do not rerun them. Audit replays vector/scalar bits conditional on saved Hp/Hq;
it independently evaluates the represented-H32 endpoint but does not recompute
every saved H product. The original baseline was reused, not rerun.

PlanSHA5ceda552b77c96167a8f37d5b05f037df4ae8fba90bf9b3ee8de4b1696539039.
Case vectorsSHAbeb78be1c41f4f88941c286e18bf8a134f15644967b6a44dfef1d2c5065e3a59.
audit_saved.pySHA52a27909518b42af8cc36d1e175ef4c5976c6b198f4ba5a3def82756ded40484.
Source9tests and audit7tests passed. Actual case0.9345s; saved audit0.5725s.

## Useful next local work

Two agents prepare `single_pass_cohort_v1`, fixed frames998,1004,1010,1016,
bothcoldstart originalP2/P2 and candidateP1/P1, same fixed seed0permutation,
same matrix perpair and unchanged acceptance. Eight source solves are required:
old warm-start controls are not valid cold-start denominators. Every input and
reference already exists in the qualified temporal bundle. No extension case
has been run at this writing. Root must review sources/tests/protocol before
running the fixed batch, then use the separate independent audit. These are
correlated temporal frames, not independent chemistry workloads.

## Ready future native source/control work

1. `matched_ordinary_candidate_v1/candidate-v1`: onlype.csl differs from the
   compensated source; kernel/1000matrixfiles/route/status/clocks unchanged.
   Removes972declared correction bytes. Sixteen tests passed.
   Manifest14756e8237099890ecd78241b5acf25587ad8c1799c75640751f6b9245f51b3b.
2. `matched_ordinary_compile_v1`: adapters generated,18tests passed, noprepare
   or launch. `control.py prepare --prior-receipt SHA` requires the actual
   currentq55receipt and completedACK. Ordinary numerical failure is allowed
   as a baseline outcome; root scheduling still depends on currentq55result.
   controlSHAb2274aed3f336c55bcda59de22eb1d0e9e9dfd1ab3fa5c6ee63495b2afb05559;
   remoteSHAd0fb0d5aa31a896d2af31751271b0d2406e41efb4160127aa458fa38a04ffa6a.
3. `compensated_repeat_v1/source_tools/candidate-v1`: three sequential epochs,
   q55/q48/q55, mode0. Onlyguards/commentschanged,8tests passed.
   Manifest8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a.
4. `compensated_repeat_v1/driver_tools`: actual one-session3call implementation,
   per-epoch raw input/poison/output snapshots, separate numerical-output cases,
   independent custody replay,7tests passed in tests-v2 (failed fake-state tests-v1
   preserved). No actual repeat compile or remote wrapper exists yet. Contract.md
   describes exact packaging and CLI. Future actual build receipt required.

Currentq55source admits epoch1 only. It cannot qualify in-session resets. A
matched ordinary single-mode binary is necessary to isolate arithmetic overhead
from the old multi-mode build. One paired interval is not a timing distribution.

## Other completed local investigations

- Mixed localKahan/ownerNeumaier and viceversa pass12nondirectional host cases.
- DirectionalKahan-local/Neumaier-owner passes12cases but q55proxy4.6858e-7
  has less margin than directionalNeumaier/Neumaier4.1074e-7. No native claim.
- Accurate pure-auxiliary accepted20frames already existed. New saved-event
  ledger gives3444prospective packedSUMphases vs3744logical sums; do not repeat
  thoseCPUtrajectories or claim projectedaccuracy superiority.
- Blockpreconditioning alreadyhasCPUhistory. Moleculartriplesareunsupported:
  sourcehasno moleculeIDs and priorinferencefailed. Current3rows/PE are random
  numericaltriples. No fabricated molecular mapping or per-molecule neutrality.

Progress this goal step is genuine but limited: completed fullcompile, launched
native numericalscreen, verified CPU count simplification, implemented paired
baseline/repeat readiness. No publishable result or full native accepted solve
has been established. Do not mark the persistent goal complete.
