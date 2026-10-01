# Prior work limits the novelty claim

The sources below were inspected on 1 October 2026. This is a focused screen,
not an exhaustive review or a proof that a QEq-specific contribution is novel.

- Jonathan Shewchuk's author page describes adaptive exact predicates that
  increase arithmetic work only when necessary to decide a sign correctly.
  Therefore an approximate filter followed by exact fallback cannot itself be
  claimed as our new general idea. The page concerns geometric predicates, not
  a QEq solver benchmark. [Author page](https://www.cs.cmu.edu/~quake/robust.html).
- Rump, Ogita and Oishi's Part II explicitly includes an algorithm to determine
  the sign of a floating-point sum as well as rounded and directed results.
  This directly limits any novelty claim based on exact summation or sign alone.
  We inspected the publisher abstract and metadata, not the full paper's proofs.
  [SIAM paper](https://epubs.siam.org/doi/10.1137/07068816X).
- Neal's author-submitted abstract describes exact superaccumulator summation
  and order-independent results. Fixed-point integer accumulation of FP32 charge
  is consequently an established arithmetic technique, not an original discovery
  in this project. Reported performance in that paper is not transferable to our
  host interpreter or WSE layout. [Author paper](https://arxiv.org/abs/1505.05571).

Our inference is narrower: a QEq-specific contribution would need to show that
certified stopping decisions prevent consequential failures or unnecessary work
on prospective cases, with paid costs and a clear distinction from these methods.
The current evidence only establishes reduction-dependent classification on a
previously exposed saved-vector population and a constructed boundary witness.
