# Independent Kahan-control review

The one actual saved-trace audit passed. The first online return at update 55
also passes the common offline gate: true projected relative residual
4.0809145556e-7, maximum charge error 3.1809986667e-7 e and scaled neutrality
2.0298905882e-9. Absolute total charge is 2.9802322388e-6 e, which fails the old
1e-10 e absolute criterion. These two neutrality definitions remain separate.

The audit checked all 55 updates, six canonical-order Kahan checkpoint products,
five restarts, first-return decision, complete vector/transition inventories and
the full arithmetic ledger. The prior CSR trace matches through update 16,
including the first checkpoint's input charge; Hq first differs there. The
independent checkpoint implementation forms canonical coefficient products
before its row-position sweep, rather than importing the production model.
Tiny cancellation controls compare both implementations to integer/dyadic
binary32 rounding. The original projection, recurrence and true-quality
functions remain unchanged in the adapted checker.

Eight synthetic groups passed in tests-v2. The preserved tests-v1 failure was
only an incorrect byte-identity assertion on a copied oracle with an additional
terminal newline. Original pinned bytes and normalized source equality were
verified before the actual audit. No numerical code was changed to fit source
results.

The sole audit child used 1.078125 CPU seconds and 1.642862 wall seconds and
terminated normally. It performed 67 audit-only H equivalents: 55 saved Krylov
products, six Kahan checkpoint reconstructions and six offline quality products.
It ran no iterative solver or reference solve. These audit operations are not
candidate work. Full arguments and file pins are in launch-v1/result.json.

Actual audit result SHA-256:
`9076f0ad3439788305fee56357b2d7701adafd1183a982805372d26ef2343b8b`.

This closes the missing standard full-solver control on this one geometry.
It does not establish device time, chemical accuracy or a new algorithm.
