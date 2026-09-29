# Reviewed fixed three-arm execution

All new-case source/reference gates passed before the first candidate launch.
Root read the complete unchanged core/model, new driver, all six tiny driver
test groups and final passing receipt. No candidate outcome has been inspected.

Plan SHA25672b552b176fb9009c41cda4d01e8187aaa1c6020306f17c263191bf95848c39b.
Driver SHA25638d4627f3c8e5c912b7a1034a696e756b040db7437e8f889a2aba539d62e6d02.
Core SHA256d8b43c4e6d767c1c33ce14914249af48cf211661099a6fc789079da54e0233e3.
Model SHA2566091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452.

Source validation SHA2562da42c8091d97fd843e19d27552f918caea0f4e76427ae90ccd72fca29671d1c.
Reference result SHA256a1c382a15e23d73825af844ef17a5319402ebc11c663065342cbe8cbfff682b2.
Independent reference audit SHA256f920df78b2e22d5b504a74b2eb624cc4a1a9076ae6e7a8d9ff1f54532594522f.
Bundle manifest SHA2562075f20d2e319856d97a676a228f39acbf4c258348b06b97add1f5bd147683b5.

The new bundle is ../r1_1000_qeq_v1/reference/evidence-v1/solver-only.
Launch csr, pairwise, blocked sequentially, once per arm, each under the reviewed
../r1_1000_qeq_v1/local_once.py120second whole-child CPU/wall watchdog.
Fresh source directories are case-csr-v1, case-pairwise-v1, case-blocked-v1;
parent receipts are run-csr-v1, run-pairwise-v1, run-blocked-v1. No retries.
Read each parent completion receipt before the next launch. Numerical cap,
breakdown or false acceptance never changes another arm's parameters.
An infrastructure failure holds subsequent work for review.

Candidate processes do not read this reference-aware execution record; they
receive only the numerical plan, pinned core/model and solver-only bundle.
Independent saved-trace audits follow after source termination and separate
root review of their code/tests. No device performance measurement is included.
