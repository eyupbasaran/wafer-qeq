# A cheaper known recurrence passes the first host control

The single frozen frame997/seed0 control returned an accepted endpoint after
52 updates and five accurate checkpoints: 57 H products, the same work count as
the preserved strict P2 control with the same Hp/Hq arithmetic.

| Quantity | Preserved P2 | Residual-update control |
|---|---:|---:|
| Updates | 52 | 52 |
| H products | 57 | 57 |
| Logical scalar SUM lanes | 559 | 262 |
| Prospective packed SUM phases | Not established by this comparison | 205 |

Independent FP64 endpoint checks give projected residual3.5329364e-7,
maximum charge error3.3641524e-7, and scaled neutrality5.5397609e-9. All unchanged
engineering gates pass. The phase ledger has148 width-1 and57 width-2 phases;
it includes initial and restarted preconditioners. Native guard, status and
operator collectives are excluded. The existing native pilot packages each
logical scalar together with census/error lanes, so559→205 is not an observed
or established reduction in native calls.

This is evidence that our heavily projected P2 implementation is a costly host
baseline on this input. The method is established constraint-preconditioned CG
with a residual update, described by Gould, Hribar and Nocedal (2001), Algorithm6.3.
No new solver algorithm or measured speedup is claimed. NumPy SUM association,
division and square root differ from a native implementation. A matched
source-informed SUM-association control is the next falsification test.

The independent audit recomputed the endpoint, verified the frozen source/input
joins and checked complete phase/H censuses. It did not numerically replay the
whole recurrence or regenerate H products. The full intermediate traces remain
available for that stronger check. The case ran once in8.99host seconds under a
120s watchdog; this operational duration is not a performance comparison.

Plan SHA:61bd4d54fa59798a0cf6510de56635e05d86192716053eaf9ce6e85fd9250c3b.
Result SHA:7056917c17f7bdd37eabd0aa3230e4e978db932fcfc3986680b2c145e14c6fe6.
See audit-result-v1.json and capture-v1/result.json. Failed tests-v1 and passing
nine-test tests-v2 are preserved; no failed scientific attempt or retry occurred.

Primary method reference:
https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf
