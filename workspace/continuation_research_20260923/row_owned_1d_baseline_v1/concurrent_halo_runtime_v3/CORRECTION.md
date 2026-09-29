# v3: keep NumPy inside the SDK environment

V2 completed with `FAIL_PREFLIGHT`, zero SDK sessions and `ModuleNotFoundError("No module named 'numpy'")`. The Ubuntu supervisor had imported the frozen NumPy-dependent driver before entering `cs_python`. Its receipt and ACK are preserved and become the immediate custody predecessor for fresh v3 controls.

Only that host preflight changes. Ubuntu now uses the existing standard-library ELF inspector to replay all 72 metadata objects and checks exact input-manifest/archive bytes. It explicitly does **not** claim NumPy array semantics were checked there. The frozen driver still executes its complete source/compile/ACK/ELF/input-array preflight inside `cs_python`, before constructing `SdkRuntime`; its authenticated output provenance is still mandatory. Finalization verifies both distinctly scoped proof records.

The regression denies NumPy, SciPy, SDK and driver imports in the actual generated host module and actual ELF replay; it also feeds the real lifecycle-produced manifest into the real transport validator and reaches only a stubbed SDK-command boundary. No package installation, native/source/input change, threshold change, or automatic retry is involved. All bounds and three entries remain unchanged.
