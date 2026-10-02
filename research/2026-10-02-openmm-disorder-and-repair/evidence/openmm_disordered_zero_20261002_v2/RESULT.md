# Exact false acceptance without an ideal lattice

All three small-target PCG calls returned exactly zero for every one of the 20,000 electrode charges. With no fixed charges or applied field, the projected gradient at that state is exactly minus the projected electrode target. Its RMS is therefore 0.0008 kJ/mol/e, exactly eight times the unchanged default tolerance 0.0001. This is a per-endpoint violation, not merely a disagreement between two solvers.

The three synthetic geometries are the unchanged, exposed 3D-displaced sheets from the earlier disordered warm-pair study. Their complete word hashes match. Thus an exact regular lattice is not necessary for this cold-zero-start false acceptance. This does not demonstrate generalization of the earlier 1 V retained-history response: that registered prediction failed and remains failed.

| Seed | Small PCG all-zero return | Exact residual divided by tolerance | Small CG nonzero | Strong PCG nonzero |
| --- | --- | ---: | --- | --- |
| 20261002 | Yes | 8 | Yes | Yes |
| 91357 | Yes | 8 | Yes | Yes |
| 271828 | Yes | 8 | Yes | Yes |

The small half-potential is about 8.29 microvolts, not 1 V. The stronger PCG control uses 0.008 kJ/mol/e; all methods retain the same default tolerance. Nonzero controls establish that these configurations are capable of returning a response, but do not independently certify their residuals. No residual was inferred from a charge-comparison threshold.

This study was registered after seeing the negative warm-pair study. It is an exposed-geometry mechanistic follow-up with all seeds retained, not a held-out discovery or a replacement for a failed result. No other amplitudes were searched. Nine predictions match, but no population success rate is estimated from this purposive set.

The corrected driver completed nine fresh-Context calls in 50.093 seconds and made no integration steps. The first harness attempt had one completed charge call but failed a unit-bearing API comparison before writing the vector. Its source and terminal failure are preserved separately; that unsaved vector is not counted as an endpoint or classified numerically. The recovery changed only unit extraction and check placement, not the scientific contract.

All nine raw vectors and receipts are retained. The separate audit verifies 180,000 charge words and the three exact zero-state violations. These nine endpoints are kept distinct from the 504 native-readback endpoints, 15 earlier disordered endpoints and any later artifact-qualification calls. There is still no optimized-platform result, independent-machine reproduction, MD or measured chemical impact.
