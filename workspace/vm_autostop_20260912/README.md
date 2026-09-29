# Guarded VM autostop

Installed on `i-05427334d0e0bf830` (eu-north-1), last reached at
`ubuntu@13.48.56.68`. The minute timer is enabled and active. On 12 September
2026 the user explicitly confirmed that the AWS dialog displays **Stop**.
`stop-confirmation-v1/` records that attestation and the successful guard update.
The guard is currently **disarmed**, with no countdown, because the user asked
to continue experiments and keep the VM running. No poweroff was requested.
The latest `io-diagnostic-v1-full3000-operator` job is finished, with its complete
result retrieved and locally audited, but deliberately remains `awaiting_results`
in the guard. To continue safely, register the next durable job before
acknowledging this receipt; the active job prevents a countdown even if the
controller fails. The previous full3000 runtime used this handoff successfully.
See `continuation_research_20260912/full3000_operator_v1/RUNTIME_RESULT.md`.
No AWS credentials, IAM roles or new sudo permissions were installed. No
scientific files, preserved runs, reports or presentations were changed.

## Installation and initial verification (preserved historical state)

- 15 synthetic state-machine tests pass, including the exact 1,800-second bound.
- `systemd-analyze verify` accepts both installed unit files.
- The service reports `Result=success`, `ExecMainStatus=0`.
- A harmless foreground `/usr/bin/true` job was registered and finished.
- Its terminal output was retrieved locally and hashed before acknowledgement.
- Acknowledgement correctly reached `STOP_SETTING_UNVERIFIED`, without a deadline.
- A dry-run tick did not request poweroff; cancellation returned to idle.
- The timer remains enabled/active. The VM was not shut down.

The installed timer checks approximately once per minute. With no blockers,
shutdown is requested at the first check after the 30-minute deadline, generally
30–31 minutes after acknowledgement. This has been tested with a simulated
clock, not by waiting 30 minutes or executing a real poweroff.

## Normal experiment workflow

Run new foreground experiments as the ordinary ubuntu user:

```bash
qeq-guard-run --job unique-run-id -- /absolute/path/to/reviewed-command arg1 arg2
```

The wrapper first creates a durable active job record, then starts the command
with the caller's UID. It waits for the foreground command and rejects a still
live process group before marking the run finished. Interrupted wrappers leave
the active record in place. Do not use this wrapper for `nohup`, `&`, daemonizing
commands or commands that detach work into a new session. Use explicit lifecycle
integration for such launchers, with the existing process-custody checks retained.

After retrieving and validating **all required results** locally, the controller
acknowledges the capture/manifest hash:

```bash
sudo qeq-vm-guard received unique-run-id --receipt SHA256_OF_VERIFIED_LOCAL_RECEIPT
```

The remote guard records this acknowledgement; it cannot itself prove that a
local download is complete. Do not call `received` merely because a run exited.
If any other registered job is active, interrupted or awaiting results, no
countdown starts. Failed runs also require explicit retrieval acknowledgement.

For launchers that already manage lifecycle and descendants, the equivalent
commands are `begin JOB`, `finish JOB --exit-code N`, and `received JOB` as above.
Keep them inside the permitted transport/session scope. Do not modify a frozen
scientific wrapper or add a preliminary SSH connection to a one-connection
operation. Reconcile an interrupted job only after verifying that its work has
terminated and its evidence is preserved.

## Status, cancellation and manual arming

```bash
sudo qeq-vm-guard status
sudo qeq-vm-guard cancel
sudo qeq-vm-guard --dry-run tick
```

Cancellation disarms the countdown; the periodic timer does not rearm it by
itself. A later explicit results acknowledgement or `arm` command can rearm it.
For already completed work outside this guard, after verifying its retrieval:

```bash
sudo qeq-vm-guard arm --receipt SHA256_OF_VERIFIED_LOCAL_RECEIPT
```

Arming is rejected while any registered job still awaits completion or results.
Unregistered Python/compiler/simulator/container processes and interactive
logins conservatively block shutdown and restart the full 30-minute interval
when clear. Process-name checks are an additional safeguard, not a complete
detector for arbitrary unregistered work. Always register experiments.

The countdown uses system uptime, not wall-clock time. Reboot disarms old
deadlines and marks unfinished active jobs interrupted. A state-file error,
wrong VM identity or process-inspection error fails closed. Once a poweroff
request has been issued to systemd, this guard cannot cancel it.

## One-time activation prerequisite

Actually inspect the instance's `InstanceInitiatedShutdownBehavior`. The AWS
default for an EBS-backed instance is Stop, but Terminate would delete the
instance and potentially its EBS volumes. The guard does not assume the default.
Use the console's Actions → Instance settings → Change shutdown behavior, or an
already authenticated AWS CLI `describe-instance-attribute` request. A human
confirmation of the inspected Stop value is acceptable; do not fabricate one.

Only after that real verification:

```bash
sudo qeq-vm-guard confirm-stop \
  --instance-id i-05427334d0e0bf830 \
  --evidence 'Actual verification method and observed Stop value'
```

This records a root-owned attestation and deliberately disarms the countdown.
An explicit `arm` or later completed-and-retrieved job is still required. The
confirmation command does **not** query AWS or change that AWS attribute. If
someone later changes the attribute, the stored attestation becomes stale; do
not change it to Terminate while this system is enabled. Routine operation
requires no AWS login and continues if the user's computer is offline.

No `confirm-stop`, real `poweroff`, or EC2 Stop/Terminate API call was performed
during installation or verification. Stopped VM storage can still incur charges.

## Installed paths and maintenance

- Code: `/opt/waferqeq-vm-guard/v1/guard.py`, `run_job.py`.
- CLI links: `/usr/local/bin/qeq-vm-guard`, `/usr/local/bin/qeq-guard-run`.
- Units: `/etc/systemd/system/waferqeq-vm-guard.service` and `.timer`.
- Root-only state/config/event log: `/var/lib/waferqeq-vm-guard/`.
- Local evidence: `install-v1/` and `verification-v1/` in this directory.

For a long manual pause, `sudo systemctl disable --now waferqeq-vm-guard.timer`
stops the periodic checks without deleting code, job records or results. Also
cancel any countdown first. Re-enabling after a long pause should be preceded
by `cancel`; do not rely on the old deadline. No maintenance or uninstall action
was performed as part of installation. The bounded job ledger accepts up to
1,000 distinct job IDs, then fails closed until explicitly maintained.

Future experiment records should note that this lightweight minute timer is
installed. Keep its configuration consistent across comparison arms.

Reference: [AWS instance-initiated shutdown behavior](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Using_ChangingInstanceInitiatedShutdownBehavior.html).
