# Method-owned warm-start falsifier, 23 September 2026

Both fixed frame-1 host cases passed the original independent accuracy gates. Each method used only its own accepted frame-0 endpoint. This is a zero-order previous-state start, not extrapolation, native timing, or a new algorithm.

| Method | Frame-1 cold work | Frame-1 warm work | Interpretation |
|---|---:|---:|---|
| Residual-update constrained CG | 51 updates, 4 checks, 55 H | 32 updates, 3 checks, 35 H | 36.36% fewer useful H products, including the paid initial accurate Hq |
| Reliable auxiliary CG | 109 updates, 7 accurate H, 116 total H | 78 updates, 2 initial ordinary H, 7 accurate H, 87 total H | 25% fewer useful H products; paired traversal count must be evaluated separately |

Constrained logical SUM values fall from 248 to 159; prospective mathematical phases from 193 to 125. Auxiliary logical SUM values fall from 264 to 202. These exclude native guard phases and are not time estimates. Comparing 35 versus 87 H as a latency ratio would ignore auxiliary pairing.

The warm constrained endpoint has represented-H32 projected residual 4.7629296493e-7, maximum charge error 6.3122116023e-7 and scaled neutrality 1.7608793224e-8. The warm auxiliary endpoint has 4.2080402464e-7, 3.5401931928e-7 and 1.6956615531e-8 respectively. Both also pass the separately retained source-H64 diagnostic. This does not establish force or molecular-dynamics accuracy.

The result weakens any cold-start-only performance argument. It does not currently reverse the constrained method's lower useful-product count, but no native warm-start or paired latency winner is established. The frame belongs to the same development trajectory; stronger history predictors and independent systems remain missing.

## Reproducibility and limitations

- Frozen two-case plan: `row_owned_1d_baseline_v1/cho105_full_v1/warm_start_falsifier_v1/plan.json`, SHA c29032fa2e6d844c064a3ba28b505d846d639ca5dd2cddac83affb79cc33de8c.
- Independent audit: `warm_start_falsifier_v1/audit-result-v2.json`, SHA 638913006d1d3c4b91de99af79ebbf46dcf9d71c5ea961d897a1bbafaec47016; 2/2 cases qualified.
- The first saved audit failed because inherited expected watchdog paths differed from the actual preserved names. Additive `audit_capture_paths_v2.py` binds exactly the two real watchdog files and executes the unchanged numerical auditor. No scientific case was rerun; original sources, captures and failed audit remain.
- Constrained replay covers checkpoints, the full operation ledger and the initial paid Hq. Later H products and the remaining recurrence are conditional on saved evidence. Auxiliary replay covers all 87 H products and all saved events. Neither audit predicts native division, square root or callbacks.
- Acceptance targets remain online eta 5e-7, offline residual and charge 1e-6, neutrality 2^-24; initialization and correction work remain charged. No post-result tolerance adjustment occurred.
