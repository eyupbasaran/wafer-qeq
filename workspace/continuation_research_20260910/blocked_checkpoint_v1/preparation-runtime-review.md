# Synthetic-test runtime failure and correction

The first synthetic driver-test invocation used the desktop bundled Python
runtime. It failed at import with `ModuleNotFoundError: No module named scipy`.
No test case, scientific input read, source trajectory or actual audit ran.
The command output is preserved in the task tool transcript. No output directory
or receipt was created. Measured invocation wall time was0.37seconds; charge
1second each CPU/active-wall conservatively rather than record zero.

Read-only environment inspection found the local Python311 installation with
Python3.11.7, NumPy2.4.4 and SciPy1.17.1. No package was installed or changed.
Use that runtime for a fresh synthetic invocation after this review. Charge
1additional second each for the runtime-version inspection. The source case
remains unrun and must pass exact old-trace prefix comparison after execution.

Runtime path:
`C:/Users/eyupa/AppData/Local/Programs/Python/Python311/python.exe`.
