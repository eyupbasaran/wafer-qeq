# Setup Notes

## Cloud Simulator Runner

Provider: AWS EC2
Public IP: 51.21.180.94
OS: Ubuntu 24.04.4 LTS
Architecture: x86_64
Container runtime: Apptainer 1.5.1

## Cerebras SDK

SDK version: 2.10.0
Build: sdk-202604101435-4586d3f0d8
Install path: `/home/ubuntu/software/cerebras/sdk/cs_sdk`
Environment file: `/home/ubuntu/cerebras_env.sh`
Examples path: `/home/ubuntu/software/cerebras/sdk/cs_sdk/csl-extras-202604101435-6-d2f7d96e/examples`

Verified tools:

- `cslc`
- `cs_python`
- `sdk_debug_shell`
- `csdb`
- `cs_readelf`

Smoke test result:

```text
SMOKE CHECK COMPLETED SUCCESSFULLY
```

## GitHub Runner

Repository URL used for registration: `https://github.com/eyupbasaran/cerebras-lab`
Runner name: `cerebras-ec2`
Runner labels: `cerebras`, `linux`, `x64`
Service: `actions.runner.eyupbasaran-cerebras-lab.cerebras-ec2.service`
Status after setup: active/running

## Local Git Notes

Local branch: `main`
Remote configured locally:

```text
origin https://github.com/eyupbasaran/cerebras-lab.git
```

Local push is blocked until this machine is authenticated to the GitHub account or organization that owns `eyupbasaran/cerebras-lab`.
