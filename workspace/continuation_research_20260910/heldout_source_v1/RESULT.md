# Stock-MD feasibility pilot: passed basic viability

10 September 2026. One stock serial LAMMPS process completed exactly 100 steps
(50 fs), using the pinned original water3000 model and official velocity seed.
All 13 bounded files were retrieved. No exporter, new matrix/reference, candidate
solver, compiler, simulator or physical hardware execution occurred.

| Check / observation | Result |
|---|---:|
| Atoms and composition | 3000; 1000 O, 2000 H |
| Saved full states / thermo records | 2 / 11 |
| Integrated 100-step loop | 20.1637 s |
| Entire source process wall / CPU | 20.59323 / 20.58571 s |
| Retrieved files total | 1,260,335 bytes |
| Temperature range | 297.91–304.87 K |
| Pressure range | 780.34–5433.74 atm |
| Cell | Fixed 31.0430456 Angstrom periodic cube |
| Unexpected warnings / nonfinite state | None |

IDs/types/cell were preserved and initial positions matched the original input
modulo periodicity (maximum difference 3.56e-15 Angstrom). The known X valency
compatibility warning was retained and accepted. This is a short, viable source
trajectory, not evidence of equilibrium. High instantaneous pressure and changing
raw total energy under NVT were reported rather than used as unsupported rejection
criteria. No chemical accuracy or numerical-policy improvement is established.

## Independent validation and preserved failures

Root invoked three versioned saved-output audits, without rerunning MD or SSH.
The first stopped on Windows-local path serialization. The second stopped on
Windows CRLF versus Linux LF protocol JSON. Both failure receipts and their exact
auditor versions are preserved. V3 independently verifies the exact remote Linux
serialization and sealed protocol object; its local path allowance is exact and
does not relax remote path checks. The post-run parser-qualification receipt is
explicitly labelled post-run. Numerical/state acceptance rules did not change.

Final root audit: `review/actual-pilot-v3/result.json`, status
`PASS_STOCK_MD_PILOT_BASIC_VIABILITY`. Source records are under
`retrieved/pilot-r1-100`; bounded transport and manifest remain preserved.

## Cost-informed next stage

Linear planning gives roughly 50.4 minutes for three 5000-step replicas, before
operator qualification and solver tests; this is an estimate, not a bound or a
performance result. Stage only the first frozen sample, R1_1000 (0.5 ps), first.
Its nominal integration cost is about 202 seconds. All other seeds and sample
times remain pending and unchanged. The successor plan is
`../heldout_r1_1000_v1/PLAN.md` and requires its own fresh namespace and one launch.

The useful research question remains whether the fixed numerical policy survives
new evolved operators. This pilot does not answer it; it establishes that the
needed geometries can be produced within a practical staged budget.
