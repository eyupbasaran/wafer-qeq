# Report implementation and verification plan

Audience: technical. Decision: select a defensible next research investment under simulator/VM-only access. No automatic publication or remote run. Existing reports untouched.

Primary surface: portable canonical HTML, also used for downstream PDF conversion. The initially missed report-to-pdf reference was located under build-report/report-to-pdf/SKILL.md and read by the main agent. Its static-source browser-print mechanics and the PDF skill's rendered-page QA apply. No independently authored HTML runtime. The packaged report builder validates and verifies its own canonical reader.

Technical structure mapping: title and technical summary unchanged; definitions precede numerical findings for interpretability; prior profiling, workload definitions, pilots, prior work, proposed mechanism, evaluation/stopping rules, feasibility, sources. Dedicated model and evaluation sections satisfy methodology requirements. Further questions are integrated in feasibility and stopping rules. Sources are explicit because this is deep research.

Visual contract: one grouped bar chart, comparison family, nine valid numerical configurations at FP64 rtol 5e-6. Horizontal axis categorical configuration, vertical axis iterations from zero, two RHS series with a visible legend. Full-width. Zero numerical baseline. Context fields include ordering/block size/precision/tolerance/workload. Chart does not imply latency. Supporting workbook contains reviewed chart data and source descriptions. Other tables serve exact multi-metric lookup, especially memory/halo vs iteration tradeoffs, and literature comparison. No time-series chart for single-frame water. No scatter for three aggregate configurations.

Validation: independent recurrence and block-action checks inspected; true residuals and input hashes preserved; source reconstructed vs exact-exported distinction explicit. Final strength control must be included in summary and recommendation, since it falsifies the naive motivation. No claim that CPU timing, halo count or iteration count is device speed. No claim of proof of global SPD from Ritz estimates.

Uncertainty: no second large chemistry qualified, no physical hardware, no current-cycle validation of new candidates, no guaranteed novelty or acceptance. Full future 48-hour campaign remains unstarted. Tables and prose reviewed together before artifact build.
