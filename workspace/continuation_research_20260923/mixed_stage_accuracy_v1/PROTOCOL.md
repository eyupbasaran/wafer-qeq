# Fixed mixed-stage compensation screen

Compute only local Kahan / owner Neumaier and local Neumaier / owner Kahan
on the frozen q48, q54 and q55 inputs. Cross increasing/decreasing local
column order with increasing/decreasing owner-block order: 24 new modeled
products. Reuse, without recalculating their products, the exact saved
Kahan/Kahan and Neumaier/Neumaier controls from compensation_local_v1.
Authenticate the original model, numerical auditor, control result and
control archive. Verify all reused array bytes and matching input identities.

Keep the existing 5e-7 projected product-error screen and the independent
q55 host residual proxy unchanged. Report all individual cases and all
unprojected errors. Local partials are one FP32 word; no correction sideband
is transmitted. Kahan returns its sum, whereas Neumaier returns sum plus
correction. Do not mix those correction conventions.

Use the original pinned FP32 arithmetic and partition functions. This host
screen does not emulate north/south train splitting, asynchronous arrival
order or compiler lowering. It is standard implementation tuning, with no
native numerical, timing, full-solver or novelty claim. The running native
Neumaier candidate and all existing evidence remain untouched.

Run compact composition tests, then one exclusive local result operation
with an external 120-second cap and a cooperative 105-second cap. No SDK,
compiler, network or remote operation is authorized by this protocol.
