# G1 simulator trust-boundary amendment

Date: 2026-07-28  
Owner: Eyüp Başaran  
State: prospective, before D0  
Machine-readable authority:
`provenance/g1/exp016-simulator-trust-boundary-v1.json`

## Decision

The simulator campaign uses a non-hostile dedicated-VM scientific
reproducibility boundary. The operator, the pinned Cerebras SDK image, and the
qualified container runtime are trusted components. This work does not claim
resistance to a malicious process running as the same Unix user or to a
malicious root administrator.

This prospectively narrows the stronger isolation assumptions in
`B0_EXECUTABLE_READINESS_AND_RUNBOOK_2026-07-26.md`; it does not silently mark
any of B0's unimplemented mechanisms as complete. The original hostile-host
profile remains a separate unqualified profile. No result observed before this
decision may be promoted into the new campaign.

## Required dedicated-VM controls

Every qualifying attempt requires all of the following:

- an exact clean source tag descended from `private-g0-source-v2`;
- the CPython 3.12.3 host-control lock and a separately identified in-SIF
  Python runtime;
- byte and filesystem-identity records for the compile wrapper, dedicated
  version-probe launcher, `sdk_debug_shell`, Apptainer closure, SDK SIF, and
  in-SIF `cslc-driver`;
- exactly one authenticated SDK SIF selected by the launcher chain;
- no concurrent experiment on the VM, an exclusive campaign lock, and a
  pre/post process census;
- a fresh private root for every attempt, bounded subprocess groups, and
  recorded cleanup;
- recorded endpoint and network-egress state;
- retention of every attempted fixture, including failures.

The version probe and compile launcher are distinct authenticated executables.
The probe must run the exact in-SIF driver path and return exactly
`CSL version 2.10 (Cerebras SDK)` followed by LF. The host `cslc --version`
interface is not a valid substitute: SDK 2.10 parses it as a missing source
filename.

## Gate order and leakage boundary

The gates are orthogonal and sequential:

1. G1-S source/protocol freeze.
2. G1-L same-host SDK/runtime qualification.
3. D0 one retained, discovery-only compile that is never promotable.
4. F0 output-schema and negative-mutation freeze.
5. C0 two fresh compile audits and C1 independent legality/headroom audit.
6. U0 untimed line, branch, and congested simulator transductions.
7. N0 timer-free chemistry correctness.
8. T0 prospectively frozen simulator timing.
9. H0/H1 physical WSE-3 qualification and timing.

Before T0, `sim_stats.json` is hashed and quarantined without parsing. Host
wall time is administrative only. A failed fixture remains in the denominator;
a repair requires a new source tag and a new campaign. Result-based reruns,
case dropping, and SDK-version shopping are forbidden.

## Current authorization state

Compiler observation, compile promotion, simulator launch, timing analysis,
physical WSE launch, and performance claims are all false. This amendment is a
protocol decision, not execution evidence.

Physical WSE-3 access is not needed for G1-S through T0. It first becomes
indispensable at H0, when site-specific firmware, fabric, queue, timer, and
physical readback facts must be measured. A professor or PI is therefore not a
current technical blocker. The normal contact trigger is a frozen readiness
packet after all three U0 fixtures pass.
