# Experiment016 external isolation launcher: reviewed design

Date: 2026-07-26  
Status: design only; no compiler, simulator, or WSE execution is authorized  
Classification: development source engineering; nonpromotable

## Decision

Experiment016 must not treat a JSON object containing isolation booleans as
evidence that isolation happened.  The launch boundary therefore has three
separate, content-addressed artifacts:

1. a **static launch profile** that fixes every admitted executable, file
   descriptor role, namespace, mount, cgroup, environment, child command, and
   output channel;
2. a **disposable-host qualification receipt** that proves the implementation
   enforces that profile under success and adversarial failure modes; and
3. a **per-run attestation** reconstructed outside the campaign tree from raw
   kernel observations made before the compiler can run.

None of the three artifacts can authorize execution by itself.  Activation
requires a reviewed source change that pins all three, closes G0, passes the
Ubuntu no-skip source lane, and changes multiple independent gates.  The
current values of `OBSERVATION_INVOCATION_READY`,
`FD_PINNED_EXECUTION_READY`, and `REGISTERED_TRUST_ROOTS` remain respectively
`False`, `False`, and `None`.

## Security objective

The first allowed process will be a compile-only, untimed, diagnostic
observation.  It must be impossible for that process to:

- discover or use a Cerebras endpoint;
- launch Fabric Simulator or a WSE job;
- modify the sealed source tree, SDK image, launcher, contract, or verifier;
- write outside its fresh campaign subtree on the host;
- escape the complete memory, process-count, output, or wall-time bounds;
- retain a descendant after the parent reports completion;
- substitute a pathname after its bytes were admitted;
- reuse a request, campaign, claim, or diagnostic from another run; or
- produce an artifact that is accidentally eligible as performance,
  production, simulator, WSE, or scientific evidence.

The design assumes a non-malicious Linux kernel and root-owned host setup.  It
does not claim protection from a compromised kernel, firmware, hypervisor,
host administrator, or a hostile root-owned Apptainer installation.

## Trust split

| Layer | What it establishes | What it cannot establish |
|---|---|---|
| G0 source seal | exact clean commit, annotated tag, singular origin, license/provenance boundary | runtime isolation |
| static launch profile | exact intended mechanism and admitted closure | that the mechanism worked |
| source-only Ubuntu receipt | canonical parsers, fixed FD protocol, inert FD execution, hostile-input rejection | namespaces, mounts, cgroups, egress denial, SDK behavior |
| disposable-host receipt | kernel-enforced behavior and cleanup for an inert probe | compiler correctness or performance |
| per-run attestation | actual namespace, privilege, mount, cgroup, FD, and environment state before the child | scientific validity |
| independent importer/TCB | request binding and noneligibility of retained observations | trust in the compiler output |

## Fixed process boundary

The supervisor must open and verify every external object before it creates
the launcher.  The launcher receives a closed, ordered FD protocol rather than
caller-controlled pathnames:

| FD | Role | Required custody |
|---:|---|---|
| 3 | canonical observation request | sealed read-only regular file |
| 4 | parent/launcher control channel | `SOCK_SEQPACKET`, peer credentials checked |
| 5 | sealed source root | `O_PATH` directory descriptor |
| 6 | fresh campaign root | `O_PATH` directory descriptor |
| 7 | exact Apptainer executable | verified executable descriptor |
| 8 | exact SDK SIF | verified read-only regular-file descriptor |
| 9 | sealed external-executable closure manifest | verified read-only regular file |

Any extension must increment the protocol version and fix the complete new FD
ordering.  No ambient directory, cgroup, control, network, credential, or
endpoint-bearing descriptor may cross the boundary.

The supervisor must execute the launcher from a held verified descriptor
using `execveat(..., AT_EMPTY_PATH)` or a demonstrated equivalent.  The
launcher must execute Apptainer from a held verified descriptor.  Passing a
previously verified pathname to `subprocess.Popen` is not sufficient.
`/proc/self/fd/N` handoff is acceptable only if qualification proves that the
exact held inode is consumed, survives the required shebang/ELF transition,
cannot be replaced by a pathname race, and does not leak to the compiler.

## External executable closure

Pinning only `/usr/bin/apptainer` is insufficient.  Qualification must capture
and independently verify its ELF interpreter, dynamic libraries, starter
binaries, configuration, subordinate-ID configuration where used, and every
helper actually opened by the inert launch.  The closure is deny-by-default:
an unlisted executable or configuration open terminates qualification.

The preferred SDK path is one outer execution of the pinned SIF.  The host
`cslc` and `cs_python` wrapper scripts must first be inspected to determine
their exact in-image command and paths.  The design must not nest their
Apptainer invocation inside another container or guess an in-image executable.
Once the direct SIF command is frozen, unused host wrappers must be removed
from the execution trust root; they may remain separately recorded as
lineage evidence.

## Namespace and privilege profile

The qualified worker must have distinct user, mount, PID, IPC, UTS, and
network namespaces.  The parent records its namespace `(device, inode)` pairs,
and the worker reports its pairs over the protected control channel before
`GO`.  The expected pairs must differ, the worker must be PID 1 in its PID
namespace, and the mount root must be recursively private.

Before `GO`, the independent parent must verify:

- `NoNewPrivs: 1`;
- empty effective, permitted, inheritable, ambient, and bounding capabilities;
- the fixed UID/GID maps;
- the reviewed seccomp state and filter identity, when used;
- no unexpected child-visible descriptor;
- no endpoint-bearing environment variable or container alias; and
- the exact literal environment digest.

Apptainer flags such as `--containall`, `--userns`, `--pid`, `--ipc`, `--uts`,
`--net`, `--network none`, `--cleanenv`, `--no-eval`, and `--no-privs` express
requirements.  They are not proof.  The exact flags and their ordering remain
unresolved until the installed Apptainer build and SDK wrappers are inspected.

## Mount profile

The only writable host-backed subtree visible to the worker is the fresh
campaign root.  This is deliberately narrower than saying that the container
has only one writable filesystem: private in-memory `/tmp`, `/var/tmp`, and
home filesystems may exist if the static profile lists them and they cannot
write through to the host.

Before `GO`, the worker sends raw `/proc/self/mountinfo` over the protected
channel and performs an active probe matrix:

- sealed source: readable, write denied;
- SDK SIF/root: readable, write denied;
- campaign subtree: write succeeds;
- every other listed host-backed mount: write denied; and
- unlisted mount: fatal.

The parent independently parses the raw mount table, checks the source and SDK
mount flags, checks recursive-private propagation, and verifies the exact
allowlist.  A digest asserted by the worker without retained raw mount data is
not evidence.

## Network profile

The worker receives a private network namespace with no external interface or
route.  Empty routing tables alone do not prove egress denial.  Qualification
uses a controlled sink outside the worker namespace and records IPv4 and IPv6
TCP/UDP, DNS, and raw-socket probe outcomes.  No qualification probe contacts
the public Internet or a Cerebras endpoint.

Each actual compile rechecks the namespace identity, links, routes, resolver
state, and fixed negative probe before `GO`.  Any unexpected interface, route,
resolver, socket capability, or endpoint environment value is fatal.

## Whole-tree cgroup profile

Per-process rlimits remain defense in depth, but the worker must be born in a
fresh delegated cgroup-v2 leaf with exact `memory.max` and `pids.max` values.
The preferred bootstrap is `clone3(CLONE_INTO_CGROUP | CLONE_PIDFD)` so the
first worker instruction is already contained.  Attaching a live process by
writing `cgroup.procs` leaves a pre-attachment escape window and is not an
accepted fallback.

`ResourceLimits.max_processes` is the external launcher's exact `pids.max`
boundary. It is not a request to set `RLIMIT_NPROC`: on Linux that rlimit is
enforced against every task sharing the worker's real UID, rather than against
the worker's process group. It can therefore reject legitimate child creation
because of unrelated ambient services and cannot prove a whole-worker-tree
bound. The process-group supervisor deliberately leaves `RLIMIT_NPROC`
unchanged.

The concrete memory and PID values remain unresolved until the compiler's
minimum compile-only requirements are measured outside the qualifying run.
The launcher retains a pidfd, bounds both streams, enforces one total deadline,
and does not release the host lock until:

- the pidfd is reaped;
- `cgroup.events` reports `populated 0`;
- no stdout/stderr/control writer remains;
- the cgroup is removed; and
- every private mount and namespace is gone.

Absence of delegated cgroup v2 or `CLONE_INTO_CGROUP` support is a hard host
qualification failure, not permission to weaken the profile.

## READY / GO / TERMINAL protocol

The compiler cannot start while isolation is being checked:

1. the parent opens and verifies all trust roots and creates the claim, lock,
   request, fresh cgroup, control socket, and output pipes;
2. the launcher constructs the worker in its cgroup and namespaces;
3. a minimal source-reviewed preflight reports raw kernel facts over FD 4;
4. the launcher closes all descriptors not in the exact child allowlist and
   sends `READY`;
5. the parent independently validates the report against the static profile;
6. only an exact `GO` frame permits the fixed in-SIF compile command;
7. every exit path sends one bounded `TERMINAL` frame or is classified as
   abrupt failure; and
8. the parent completes whole-tree cleanup before emitting a noneligible
   diagnostic.

The compiler never receives FD 4, the cgroup directory FD, host directory
FDs, the request FD, or a writable attestation file.  Attestation bytes are
retained outside the hostile campaign tree.

## Required per-run attestation

The parent retains raw bounded records and independently derives:

- parent and worker namespace `(device, inode)` identities;
- `NSpid`, UID/GID maps, securebits, dumpable state, capabilities,
  `NoNewPrivs`, and seccomp state;
- raw mountinfo plus the parsed mount and active-write matrix;
- raw cgroup membership, `memory.max`, `pids.max`, `memory.events`,
  `pids.events`, and `cgroup.events` before and after the child;
- raw link, route, resolver, and controlled negative-network probe records;
- the complete child-visible FD inventory;
- request, static-profile, source-seal, launcher, executable-closure, and SIF
  hashes;
- exact outer and in-image argv digests;
- literal environment digest;
- bounded stdout/stderr lengths and hashes;
- control transcript and monotonic event order; and
- cleanup facts ending with `populated 0`.

The canonical derived receipt contains no self-hash.  Its external SHA-256 is
recorded by the observation importer.  Unknown, missing, duplicate, reordered
protocol, noncanonical, out-of-range, or request-unbound data is fatal.

## Source-only Ubuntu lane

The unprivileged GitHub Actions lane is intentionally narrow.  It may compile
a test-only launcher and exercise:

- strict canonical request and profile parsers;
- the fixed FD-role protocol;
- real inert ELF descriptor execution and pathname-swap resistance;
- a pinned-interpreter plus inert-script fixture;
- toxic environment filtering;
- exact descriptor closure;
- process-group timeout/output cleanup; and
- a mocked kernel-state transition model.

It must invoke none of `cslc`, `cs_python`, Apptainer, Fabric Simulator, or a
WSE endpoint.  Its canonical receipt has
`classification="development-source-test-only"`, records the test ELF and
toolchain as non-trust-root fixtures, requires more than zero tests and zero
failures/errors/skips, and leaves every execution, trust, timing, production,
simulator, and WSE gate false.

This should be a separate `experiment016-launcher-unit` CI contract rather
than being folded into the existing supervisor/importer receipt.

## Disposable-host qualification

Qualification uses an inert probe, not the compiler, simulator, or SDK tools.
It must run on a disposable host with the production launcher build and
perform two fresh campaigns plus all of:

- success;
- child failure;
- request replay;
- descriptor-role permutation and omission;
- launcher/contract/tool/SIF pathname replacement after admission;
- toxic environment and endpoint aliases;
- unexpected inherited FD;
- source and SIF write attempts;
- campaign path escape and hardlink/symlink attacks;
- TCP/UDP IPv4/IPv6, DNS, and raw-socket egress attempts to a controlled sink;
- timeout;
- stdout and stderr flood;
- fork bomb reaching `pids.max`;
- memory exhaustion reaching `memory.max`;
- double fork plus `setsid`;
- launcher `SIGTERM` and `SIGKILL`; and
- control-channel disconnect.

Every row must end with pidfd reap, bounded drained streams, no leaked
descriptor, `cgroup.events: populated 0`, destroyed cgroup/private namespace/
mount state, and lock release only after cleanup.  No skipped or imputed row
is allowed.  An independent verifier recomputes the receipt from raw evidence.

The host-qualification receipt remains observation-ineligible and cannot
activate source.  A separate reviewed commit must pin its external digest and
change the independent source gates.

## Kill conditions

The first occurrence of any item below stops Experiment016 execution work:

- G0 is incomplete or the source tree differs from its exact clean seal;
- the exact installed Apptainer/SDK/helper closure cannot be enumerated;
- a required executable cannot be launched from authenticated FD custody;
- the SDK wrappers imply nested or ambiguous container execution;
- user namespaces or delegated cgroup v2 are absent;
- the worker is not born in the target cgroup;
- any namespace identity or mount/privilege/network fact is missing;
- source/SIF writes succeed or an unlisted host mount is visible;
- controlled egress succeeds;
- an unexpected FD or environment member crosses the boundary;
- any adversarial cleanup row leaves a process, stream, cgroup, mount,
  namespace, claim, or lock behind;
- the raw evidence cannot be independently reconstructed; or
- any output marks itself eligible for timing, production, simulator, WSE, or
  scientific use.

## Implementation order

1. Add a strict source-only v2 development profile and parser.  It must encode
   the unresolved fields and must not expose an executable builder.
2. Add the test-only FD protocol and inert execution tests on Ubuntu, with a
   separate zero-skip CI receipt.
3. Close G0 and obtain a fresh remote public IPv4.
4. Inspect, without executing the compiler, the exact Apptainer build closure,
   SDK wrapper contents, in-image paths, kernel namespace support, and cgroup
   delegation.
5. Select fixed cgroup values and freeze the exact outer/in-image argv.
6. Implement the native launcher and independent receipt verifier.
7. Run the full disposable-host adversarial qualification using only an inert
   probe.
8. Pin the externally retained receipt in a reviewed source change; only then
   consider enabling one compile-only observation.

## Authoritative mechanism references

- Apptainer `exec` options:
  <https://apptainer.org/docs/user/main/cli/apptainer_exec.html>
- Apptainer bind and mount behavior:
  <https://apptainer.org/docs/user/latest/bind_paths_and_mounts.html>
- Apptainer networking:
  <https://apptainer.org/user-docs/master/networking.html>
- Apptainer cgroups:
  <https://apptainer.org/user-docs/master/cgroups.html>
- Apptainer security model:
  <https://apptainer.org/docs/user/latest/security.html>
- Linux `execveat(2)`:
  <https://man7.org/linux/man-pages/man2/execveat.2.html>
- Linux `openat2(2)`:
  <https://man7.org/linux/man-pages/man2/openat2.2.html>

