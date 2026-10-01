# Complete costs and position effects limit the next performance claim

The complete accepted study contains two different obstacles: FSAI loses to
direct Cholesky in every actual paired repeat of each small case, while the
larger cases exhibit substantial position-associated timing variation even in
common input preparation. Fewer iterative H products do not resolve either
issue. The original failed superiority gates remain unchanged.

All 2,100 original records were reconciled against the verified Release
manifest, terminal receipts and published summary. A separate implementation
recomputed the 100 FSAI-versus-alternative paired decompositions and all 25
first-versus-later position comparisons using Decimal arithmetic. No solver
was run and no measurement or outlier was excluded. The executable definitions
are in [PROTOCOL.md](PROTOCOL.md), [analyze.py](analyze.py) and [check.py](check.py);
[RESULT.json](RESULT.json) includes every record hash, comparison and component.

## Solver work is not complete cost

The fastest-median alternatives are identified retrospectively from the same
study, not from an unseen selection test. For each actual repeat, S is baseline
solve cost minus FSAI solve cost, O is FSAI non-solve cost minus baseline
non-solve cost, and FSAI total minus baseline total equals O minus S exactly
on the Decimal component ledger. Positive total differences mean FSAI loses.

| Case | Fastest-median alternative | Paired FSAI outcomes | Accounting finding |
|---|---|---|---|
| Water3000 | MINRES | 4 wins, 1 loss | Solve is cheaper in all five repeats, but repeat 3 has 0.487258 s solve saving and 1.850714 s non-solve offset: 1.363457 s net loss. |
| CHO105 | Direct Cholesky | 0 wins, 5 losses | FSAI solve is itself 0.000649–0.001284 s slower; non-solve adds 0.006151–0.009741 s. |
| AuO960 | Projected Jacobi | 2 wins, 3 losses | Both solve and non-solve differences change sign across repetitions; no stable advantage is established. |
| FeOH3-105 | Direct Cholesky | 0 wins, 5 losses | Only 0.000233–0.000708 s solve saving is outweighed by 0.006548–0.008955 s additional non-solve work. |
| ZnOH2-105 | Direct Cholesky | 0 wins, 5 losses | Four small solve savings and one solve loss all end in total losses of 0.004703–0.008226 s. |

These are instrumented host measurements. The decomposition establishes an
accounting identity, not why an individual component became faster or slower.
No construction or common cost is subtracted to advertise a replacement speedup.
All four alternatives per case remain available, not only the selected table.

## The same common work also varies with position

Each method appears first once and later four times in the five-process cyclic
design. The following ranges span all five methods; each number compares that
method's first-position observation with its own four later-position median.
They are descriptive differences, not confidence intervals or causal estimates.

| Case | First-position total relative to later median | First-position common input/order/Jacobi setup |
|---|---:|---:|
| Water3000 | 17.43–28.33% shorter | 13.41–22.16% shorter |
| AuO960 | 35.69–40.68% shorter | 24.31–27.43% shorter |
| CHO105 | 0.59–9.13% longer | 0.58–9.85% longer |
| FeOH3-105 | 0.38–5.24% longer | 1.08–4.02% longer |
| ZnOH2-105 | 0.08% shorter to 4.90% longer | 0.03–8.24% longer |

The 84 input identities agree across all arms and repeats; the 420 frame/method
trace-identity and logical-count groups are unchanged across repetitions. Thus
the variation is not explained by those recorded numerical workloads changing.
This does not establish its cause. There is only one observation per
case/method/position, position and repetition are coupled, and the old runs
lack per-arm CPU, GC, frequency and load telemetry. Evidence serialization
occurs between measured frame operations. Process-level CPU and sampled peak
RSS cannot retrospectively locate individual pauses.

## A concrete lifetime mechanism, not a demonstrated old timing cause

Source inspection found controller-to-LinearOperator-to-bound-method cycles.
A separate [4x4 synthetic constructor probe](../controller_lifetime_probe_20261001_v1/RESULT.json)
tests all five methods with automatic cyclic collection temporarily disabled.
After deletion of the last external controller reference, the controller, its
H64 matrix and FP32 operator remain alive in all five unchanged cases. Explicit
collection releases them. Removing the A/M callback edges releases all three
immediately in all five intervention cases.

This is a demonstrated lifetime mechanism under that test, not evidence that
the old campaign leaked indefinitely or that GC caused the measured 17–41%
timing pattern. The probe ran no solver or H product. A numerical-equivalent
release policy and a paired instrumented intervention remain to be qualified.
This is ordinary runtime engineering, not a new preconditioner contribution.

## Next gate

Before attempting a predictive selector or another performance claim, qualify
an explicit, equally paid controller-release boundary for every method and
check exact trace/endpoint equivalence. Then a small preregistered intervention
can test whether the old stateful harness changes host timing or retention;
per-method CPU/GC/liveness data and independent processes must distinguish
observed association from mechanism. It must preserve all five controls and
report failure to explain the position effect.

Even a successful lifecycle fix would not establish a publishable algorithm.
The small-case direct-control losses and missing native deployability remain
real constraints; the repair cannot be assumed to rescue FSAI. No additional
native run, parameter search or deadline extension follows from this diagnosis.
