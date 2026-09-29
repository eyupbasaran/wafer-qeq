# Independent prelaunch phase-profile review

Verdict: no concrete prelaunch blocker found. Fourteen independent driver/source
tests and six inherited, source-authenticated fake watchdog tests pass. This is
local source and fake-runtime evidence, not an actual simulator result.

The complete PE and layout sources were read. Removing their explicitly marked
PROFILE additions reproduces the preserved scalar_custom_timing_v2 source text
exactly. The additions preserve all arithmetic instructions and iteration order,
MP resources, callback flow, collectives and existing per-call clock reset.
The READY/DONE snapshots are copied after completion. INIT and twelve transport
samples occur at the existing root gather/broadcast hook. Arithmetic snapshots
surround the existing local and remote loops; remote includes the final sum and
excludes coverage verification. Added timing can still perturb scheduling.

The host requires the unchanged fixture hashes and all previous numerical and
protocol outputs. It separately requires zero split-reference bit differences.
Only the same root clock is compared to phase endpoints. Other PE arithmetic
durations are differences within each PE, with no root-clock offset assumption.
Fourteen root windows, or two reset-only windows, telescope to the corresponding
instrumented interval. All six ordinal control calls are retained. No local
maximum subtraction or exact communication-only percentage is computed.

Independent tests cover all PE event-mask/error positions; missing, duplicate,
out-of-range and nonroot phase data; same-PE arithmetic ordering and root-window
enclosure; timestamp low-word rollover; stale epoch state; input ownership under
explicit wire indexing y+8*x+64*word; every readback buffer initially poisoned;
one-bit numerical corruption even inside the numerical bound; incomplete profile
capture preservation; stop failure; and runtime-environment metadata before a
synthetic preflight failure. Fake six-call execution returns exactly 162 records,
171,008 words, 192 operations and 392 host stage markers. The fixture deliberately
contains no timestamp oracle.

Runner tests cover deadline-before-launch, one fake process without retry,
nonzero return, log-bound termination with preserved files, monitor-error
termination, and empty trace inventory. The launcher and runner were read for
namespace, deadline, custody and process-budget consistency. No subprocess, SDK,
compiler, SSH or simulator was invoked by this review.

Exact reviewed hashes are recorded in evidence-v1/result.json and
runner-evidence-v1/result.json. In particular:

- Driver: d13f813c5b86216ddf759900ce332d7a5055cb9c5607bbe31258db4ef6265a6f
- Runner: 72b7aa3a12b8926f481e62cfa3fba1237830f2386d730c8ef255492b1c820aaf
- Launcher: fe068e1b6b95949f61bbd14b153d50f3fee3d150140e2d342438cab8ddae7049
- PE: bbbf2550229ef4057b1ee2cabec3f0ad6de284516f69fe9da67899355f0e2c32
- Layout: d1a0c3e7b0d7dc1dadc5269117ffc170a3554ab42af9114789070a84d3ee5214

Actual compiled fit, simulator completion, returned endpoint consistency and
measurement perturbation remain gates for the parent-controlled operation.
