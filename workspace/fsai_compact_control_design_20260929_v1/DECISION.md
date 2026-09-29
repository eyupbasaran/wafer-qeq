# E3d decision: one proposed compile gate, no native run

**GO to proposing one separately authorized full-image compilation of this
exact candidate. NO-GO to launching it now, to simulator work, or to claiming
native fit/speedup.** The local design is concrete enough for that single
discriminating test, but not a prediction that it will pass.

Evidence: one shared continuation boundary; 79/80 source files unchanged;
four handlers have mechanically reversible continuation changes; all old and
new buffers/checks retained; 18 top-level local tests pass; previous evidence
unchanged. The hypothesis concerns code sharing, not reducing numerical rigor
or deleting diagnostic witnesses. See `DESIGN.md` and `checks-v1/result.json`.

## Proposed next phase: at most 90 minutes, compile only

Requires a new explicitly bounded user-authorized window and a fresh job,
namespace, launcher/observer and receipt. No authority remains from E3c's
consumed one-shot allowance or the expired long-solve window.

1. Freeze the exact candidate and a separately reviewed one-shot adapter.
   Verify current pinned VM, boot, process and guard identities; verify SDK
   image/helper, absence of conflicting science, shutdown unarmed, resources
   and all input hashes. If any bound cannot fit, do not launch.
2. Give advance launch notice. Exactly one **complete 35-owner plus I/O image**
   compilation; no stub/packet-only substitute. Preserve accumulation policy1,
   all original H/Jacobi paths, matrices and factor bits. Same compiler command
   as E3c except fresh paths and the documented `--verbose` diagnostic option.
3. Use a maximum 1,200-second compiler timeout with the preserved supervisor's
   bounded termination/publication behavior. Overall planning envelope:
   10 min preparation/preflight, 23 min compiler+termination, 12 min remote
   artifact publication, 15 min retrieval/local audit, 10 min Git publication,
   20 min recovery/closure reserve = 90 min. Recheck full remaining bounds at
   launch; these are admitted caps, not a duration forecast.
4. On success inspect all expected compute/I/O ELFs, every allocated section
   and PT_LOAD extent. Preserve the 48,128 B static gate and 1,024 B reserve.
   Decode all 35 matrix initializers and G/GT bits/indices/pointers, masks,
   roles/counts and ABI/readback extents from actual emitted objects.
5. Inspect the actual shared controller, all call targets and generated frame,
   stack/spill/return-address storage. Report exact evidence and unresolved
   costs. A passing static endpoint alone is **STATIC_PASS / RESOURCE_PENDING**,
   not complete fit. Do not double-count compiler-reserved storage or silently
   treat the reserve as a proven call-stack bound. Verify task/color/queue/DSR
   compatibility; retain disassembly/symbol/map evidence if available.
6. Retrieve/verify/ACK that one terminal receipt and stop. Never blindly retry an
   uncertain launch; reconcile job identity before any recovery. Keep failure
   evidence even if there are no objects/maps. No simulator auto-follow-on.

## Outcomes and stop rule

- Link failure / static overflow: STOP this compact-controller attempt; do not
  sweep annotations, weaken reserve, remove witnesses or rerun smaller images.
  A dedicated matrix-free coordinator plus compact workers or changed mapping
  is a distinct larger redesign requiring a new user choice.
- Link success but uncertain dynamic resources/callback lifetime: report
  uncertainty and NO-GO to simulator admission until the missing gate is met.
- Complete resource gate supported: propose **separate** Q1 packet/readback and
  Q2 native factor-product qualifications. Passing them would still not be a
  full FSAI-PCG solve or an accepted-solution comparison.

## Publication relevance and gaps

This is an auditable engineering step, not a new publishable performance result.
The promising hypothesis remains less H work at accepted accuracy, with its
native factor/communication cost included. Current host evidence rejects a
robust host-benefit claim; the fixed CHO example's H count (69 versus 351) also
adds 104 factor products. It cannot be equated to net speedup.

Still missing: native resource fit, closed-sender protocol/liveness evidence,
native factor arithmetic acceptance, integration into FSAI-PCG, matched
strongest-accurate-control cycles-to-accepted-solution, and unseen workload
validation (the E2 frames are already exposed). The SDK-derived accurate
two-H control remains faster than the custom dense/sparse controls. The
replicated CHO105 5.8279% saving remains case-specific. The accepted ABI27
water3000 solve is intact but supplies no matched full-size speedup claim.
Publication quality remains a research goal, not a guaranteed outcome.
