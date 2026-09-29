# Temporal full-sparse qualification source gate

Prepared and tested before any actual twenty-frame qualification. This is not an actual operator PASS. Root owns the actual invocation after reviewing the source and binding the already passed lineage result.

`test_validation.py` passed all eight groups once under the bounded local helper. Whole-child wall 0.6241975000011735 seconds; CPU 0.5 seconds; return code 0; known termination. Test body 0.078 seconds. Receipt: `tests-v1/result.json`, SHA256 `79ab7185f5dd354b570b050e4c769f1ad9f39a9462fdf1edd174b4d05155636f`. No real temporal frames, candidate solves or reference solves were processed.

The source-reversal test compares Python ASTs with the previous R1_1000 sparse validator. Every retained old function/class is unchanged except `evaluate`. Replacing its new timestep/history gates with the original timestep-zero/zero-predictor gates, removing the added validated-history call/metric and restoring the argument list gives the exact old AST. This proves the sparse assembly, complete raw inventory comparison, geometry, finite checks, five FP64 audit H applications, residual thresholds and charge algebra were not rewritten. The old standalone run-zero CLI and fixed old reconstruction-provenance constants are deliberately absent. The reconstruction kernel and all three lineage helpers are byte-exact pinned copies.

Synthetic checks cover nonzero genuine prediction history with all remaining numerical gates passing (the tiny two-atom fixture deliberately fails only the fixed water3000 count/composition), wrong timestep/history insertion/predictor/count rejection, raw zero-valued pair omission, displaced/perturbed raw pair rejection, closed-cutoff/periodic pair reconstruction, strict full-export parsing, numerical resource caps, output no-clobber/LF, lineage identity/completeness, and saved CSR/vector roundtrip/postcheck. Complete source/source-vector outputs are rehashed after all frames.

Frozen implementation pins:

- `qualify_window.py`: `3f7f3909dc4ecbfee57d08cf57c4d3d1d3c0cf93ee6a3502401ffdd40f5dbb9c`
- `sparse_validation.py`: `58c7f8ba68f3c1174dfc204c5412eb25c9ae016fd1c7433ac89713ab6bec520c`
- `kernel.py`: `7471c5cf4053cffca7601ed0b1070cbb2d98a120cfafb512cf26773aebe521cb`
- `source_history.py`: `ec30f220d31e8fe06e4ff9ad70b333c9a66265aff6893aa2a07021066edbd913`
- `source_state.py`: `e3491053d28afa1432dbc9a7c260102795e9b4772e7111e90e116b788e198de6`
- `audit_source.py`: `4275e7d6bcb2205eabebd0fb3810c399086b9e22721bab6c41433e179dee9324`
- `PLAN.md`: `6a621f8dc22f441244b370de0739d0d9a8d3c38e424bec0477d6425e6c2061ca`
- `test_validation.py`: `18b3531300a659e860bcdd31416e9285a14f0a447cfc013635502fa46a1c4498`

The internal 540-second allowance is cooperative, not a preemptive bound. Root must invoke the parent-owned single-child wrapper with its prospective 600-second whole-child CPU/wall limit and single-thread environment before NumPy import. RSS and output bounds are sampled, not hard OS quotas. A window PASS requires exit code zero, outer known-termination/budget PASS, all twenty passing frame verdicts and absence of `final_resource_failure.json`; a nominal result file alone is insufficient. Failed/incomplete output is retained. If a numerical call raises after starting, at most five unconfirmed audit H applications are reported for that frame rather than claiming an exact count.

Example invocation contract (root fills actual paths and independently reviewed pins): `qualify_window.py --root CAPTURE --lineage PASSED_LINEAGE_RESULT --lineage-sha256 PIN --plan PLAN --plan-sha256 PIN --output NEW_DIRECTORY --allowance 540`. No old timestep-zero assumptions or old matrix/charge-reference values are accepted as temporal evidence. The output preserves raw atom-value column order documented in the library; normalized t vectors are separately labeled. No H32/reference bundle is generated here.

Still excluded: global SPD certification, high-accuracy reference charges, candidate convergence, chemical/force accuracy, equilibrium, unobserved thermostat/trajectory identity, accelerator fit/timing and warm-start benefit.
