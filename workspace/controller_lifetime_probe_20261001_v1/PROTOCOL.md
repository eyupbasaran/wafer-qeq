# Small controller-lifetime falsifier

Question: after the campaign's last external controller reference is deleted,
can a LinearOperator callback cycle retain the controller, H64 and FP32
checkpoint operator until cyclic collection? This is distinct from whether
such retention caused any observed timing difference.

Inspect the unchanged five control constructors on one fixed synthetic 4x4
SPD tridiagonal matrix. No solve, H product, real frame or reference is used.
Disable automatic cyclic collection only during the small probe to observe
otherwise-hidden lifetime; restore its prior enabled state afterward. Record
weak-reference liveness after deleting the external controller variable and
after explicit collection. Compare unchanged constructors with an explicit
removal of both A/M callback edges. Preconditioner initialization is permitted
for constructing valid constrained controls and is not an H product.

Expected discriminant: unchanged constructors retain the three observed objects;
removing A/M releases them immediately; explicit collection releases all.
If any case differs, preserve the observation rather than changing the test.
The intervention is not a qualified solver modification and no host speedup,
old-campaign GC pause, thermal mechanism or production leak is claimed.

One 60-second supervised local process, zero remote action. All frozen source
hashes must match the accepted 2,100-endpoint study. This new probe preserves
all previous source/results and runs within the 1 October 09:00 UTC deadline.
