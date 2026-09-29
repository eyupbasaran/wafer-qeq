# QEq VM control

This controller uses a dedicated long-lived IAM access key. Routine operation
does not require AWS console sign-in while that key remains active. The VM is
not started during installation or authorization verification.

## Fixed target

- Account: `026090539577`
- Region: `eu-north-1`
- Instance: `i-05427334d0e0bf830`
- IAM user: `qeq-vm-controller` (programmatic access only, no console password)
- Policy: `QEqSingleVmControl`, installed as the user's sole inline policy.

Start, stop and attribute-read permissions target this one instance. Instance
description/status APIs require region-wide read permission; the controller
queries only the pinned instance. All other API actions are explicitly denied,
apart from identity lookup. EC2 outside Stockholm and control of other instances
are explicitly denied. The controller also rejects root/other IAM identities,
an unexpected account or instance owner, and shutdown behavior other than Stop.

## Use from PowerShell

From this directory:

```powershell
.\qeq-vm.ps1 status
.\qeq-vm.ps1 verify
.\qeq-vm.ps1 start -WaitSeconds 180
.\qeq-vm.ps1 stop -ConfirmStop -WaitSeconds 180
```

`status` reports the AWS state and current public IP. `verify` checks credentials
and uses AWS authorization dry-runs. `start` sends at most one StartInstances
request and can poll for the running state. A wait timeout does not resend it;
use `status` to observe progress. Running state is not proof of SSH readiness.
Stopped VMs normally have no public IP; the address is discovered again on start.

`stop` requires explicit confirmation and a successful SSH check of the existing
experiment guard: no active/interrupted jobs, no unacknowledged results and no
detected workload. Unreachable SSH, changed host keys, changed guard code or
uncertain state blocks stopping. There is no force-stop fallback. SSH pins the
existing verified host key under alias `13.48.56.68`, even when the public IP
changes. Never replace that key automatically. Do not start a new experiment
concurrently with a stop request.

This setup does not launch experiments or install a new schedule. The existing
VM-side autostop guard remains unchanged. Its 30-minute countdown is armed by
explicit result acknowledgement, not merely by starting the VM. Reboot disarms
old deadlines. Keep using the existing durable experiment job/receipt workflow.

## Credentials and security

AWS CLI v2.36.44 was installed for this Windows user from the signed official
`AWSCLIV2-User.msi`. The installer SHA-256 is
`4855dc5ec5cbab4d47d29567b72166bfc1f3ecd88f0d486289fc21c85dca441e`.

The key is encrypted with Windows CurrentUser DPAPI in
`C:\Users\eyupa\AppData\Local\QEqVmControl\credential.dpapi`.
That directory grants access only to this Windows user and SYSTEM. The AWS CLI
obtains the credential through the private `vault.py` credential provider.
No plaintext key or downloaded key CSV is kept in this project or in the usual
AWS credentials file. Never run the provider's `--emit` mode directly in a
terminal, debugger or tool transcript: that output is intended only for AWS CLI.

Encryption protects the stored file; it does not protect against malware running
as this Windows user or a fully compromised machine. Such a process could use
the key's restricted permissions, including starting this VM and causing costs.
Do not copy the encrypted credential into the repository, a report or chat.
Revoke/rotate the key from an administrative AWS session if compromise is
suspected or when access is no longer needed. This IAM user cannot create keys,
change its permissions, assume a role, create resources or terminate instances.

The one-time `qeq-bootstrap` CLI login was logged out after key installation.
Its non-secret profile entry may remain; it cannot be used without a new login.
The existing browser console session was not signed out. Routine controller
calls isolate the private AWS config and ignore other AWS credential/endpoint
environment variables. Do not rerun `bootstrap.py`: it intentionally refuses
existing local storage or an existing IAM user, and does not overwrite them.

## Evidence and test limits

- `installation.json`: dedicated identity and encrypted-storage installation.
- `bootstrap-events.jsonl`: non-secret setup stages.
- `bootstrap-logout.json`: setup CLI session logout result.
- `verification.json`: live identity, start/stop dry-runs and termination denial;
  the nonexistent alternate-target probe is explicitly inconclusive.
- `test_vm_control.py`: 21 offline controller, policy and DPAPI tests.

AWS Access Analyzer reported no findings for the policy. AWS IAM simulation
confirmed start/stop allowed and terminate/run-instances denied. The controller
was tested without a real start/stop cycle; live SSH stop-guard checks must still
run when a future explicit stop is requested. Nothing was deleted from previous
experiments, and no scientific workload or VM lifecycle change was performed.

References: [AWS CLI external credential process](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sourcing-external.html),
[EC2 per-instance IAM policies](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ExamplePolicies_EC2.html),
[Windows credential encryption](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/convertfrom-securestring).
