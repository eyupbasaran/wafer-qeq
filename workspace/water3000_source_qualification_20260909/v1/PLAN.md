# Water3000 single-frame source qualification

Authorized task: begin the first research step on the existing VM. Qualify the water3000 starting configuration directly against pinned LAMMPS output. This is a new, separate operation; no old Run002/Run003 or profiling campaign is invoked.

1. Read-only SSH inspection of the most recently supplied host, ubuntu@13.48.56.68, using crbrs.pem and strict known-host verification. One connection attempt per invocation; no automatic retries.
2. Locate existing pinned stock/exporter source and executable identities. Reuse only verified builds; if rebuilding is needed, write only to a fresh qualification namespace and keep concurrency/resource use bounded.
3. Stage the pinned water inputs in the new namespace. Derive two matched single-setup-frame inputs: run 0, identical initial conditions/settings, stock fix versus exporter fix. Preserve the original input and document every change. No MD trajectory or simulator campaign.
4. Compare source stock/exporter sorted charges and coordinates; ensure export does not perturb the source result. Preserve raw logs, raw half-edges and auxiliary vectors.
5. Validate one raw frame through a sparse path: atom identities/types, half-edge multiplicity, reconstructed CSR, RHS signs, source and unpreconditioned true residuals, total charge, KKT/charge algebra. Compare exact exported operator against the prior reconstruction candidate. Do not force the old multi-frame converter or densify for its existing tests.
6. If default source tolerance cannot provide a required reference, stop and report the issue or run a separately named matched tighter-reference pair with an explicit prospectively documented change. Do not relax thresholds after observing outcomes.

Preserve all existing local and remote data. No cleanup, global package changes, physical WSE execution, Cerebras compilation/simulator, throughput claims, or deferred 48-hour campaign. File and operation outcomes are recorded with fresh no-clobber outputs.
