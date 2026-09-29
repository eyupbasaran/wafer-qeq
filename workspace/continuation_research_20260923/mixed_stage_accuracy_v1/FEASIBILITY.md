# Mixed-stage result and possible CSL follow-up

The fixed host screen passed both mixed arms on all 12 input/order cases.
No native candidate was changed, compiled or executed here.

| Local / owner accumulation | Maximum projected product error | Worst q55 host residual proxy |
|---|---:|---:|
| Kahan / Neumaier | 3.2123653e-7 | 4.3739032e-7 |
| Neumaier / Kahan | 3.1529746e-7 | 4.4569298e-7 |
| Kahan / Kahan, reused control | 3.6457196e-7 | 4.6717636e-7 |
| Neumaier / Neumaier, reused control | 2.6580772e-7 | 4.1074334e-7 |

Both metrics retain the existing 5e-7 screen. These are selected host
associations, not predictions of the asynchronous native operator. The
Neumaier/Neumaier arm retains the largest observed numerical margin.

## Minimal source implications

Source references below refer to the frozen
`compensated_spmv_candidate_v1/candidate-v1/source/hypersparse_spmv/pe.csl`.

For local Kahan / owner Neumaier, retain the existing Neumaier helper for
owner accumulation and add a distinct scalar-pointer Kahan helper for only
the north/south product additions (lines 664 and 698). Its explicit stages
are `adjusted = value - c; t = sum + adjusted; c = (t - sum) - adjusted;
sum = t`. Both algorithms use four FP32 additions/subtractions per update;
Kahan removes the two magnitude extractions, comparison and data-dependent
branch. This is a possible instruction/control saving, not a measured speedup.

The north/south merge at lines 851-855 needs a deliberate arithmetic policy.
It currently merges `(sN, cN, sS, cS)` as Neumaier states and rounds the final
sum plus correction. Kahan's stored correction is not that positive low
component. Under the standard Kahan finish used by this host model, each
direction would emit only its `s`; the existing Neumaier merge can combine
those two emitted words. This directional variant must be checked by a
fixed directional host screen before any new native candidate. Alternatively
merging negative Kahan corrections would be a different, separately specified
arithmetic policy; the present screen does not test that choice.

For local Neumaier / owner Kahan, the three owner additions at lines 873,
966-967 and 1003-1004 would use Kahan. The owner output at line 710 must stop
adding the stored correction, since the tested Kahan finish returns the sum.
The existing north/south Neumaier merge would remain unchanged.

Both variants can reuse the same correction arrays and their initialization
at lines 1844-1848: 972 bytes of declared correction state for this geometry.
Neither implies a smaller compiled image. An additional helper, inlining and
temporary allocation can change the ELF footprint, so fit still requires a
fresh compiled memory check. Do not reuse the serial-Hq manual DSR helpers in
the ordinary trains. Keep scalar arithmetic and validate the new compiler
context against the native numerical gate.

The running Neumaier candidate is the primary experiment. The mixed arms
provide standard tuning options if its verified numerical accuracy passes
but overhead is excessive; this is not an independent novelty claim.
