# Operational stop and preserved partial progress

The exact owned SDK group23266 was manually stopped after observation showed that the full run would consume an impractical fraction of the research window. The preserved detached publisher/supervisor were excluded from the signal group. The stop record confirms group termination after TERM/KILL and zero direct remote file writes. The first v1 stop attempt was rejected before any signal because Apptainer had replaced the leader command line; the narrowly corrected v2 binds the observed three-process ancestry, start ticks, commands and working directories.

The original operation remains `FAIL_RUNTIME`, SDK exit -9, with no complete solver readback and no numerical acceptance claim. This was an operational budget decision, not observed numerical nonconvergence. Actual runtime wall duration was2068.11s.

Canonical runtime receipt: `8e3f1f884a9b1644536dda239902c0963c430566fcdbd9e2963745e38de046b1`. All1064 returned files were verified and acknowledged. The acknowledgement confirms no live compiler/container/simulator, `final_shutdown_requested=false`, and `final_deadline_uptime=null`. The VM remains on.

Preserved sim.log shows two completed updates and the third H launch:

| Marker | Cycle |
|---|---:|
| Cold start |215958|
| H1 launch |261304|
| H1 callback |713048|
| Update1 complete |736873|
| H2 launch |765046|
| H2 callback |1216790|
| Update2 complete |1240485|
| H3 launch |1268658|

Both observed H launch-to-callback intervals are451744cycles. The first two inter-launch intervals are503742 and503612cycles. Their H-path fraction is approximately89.7%. This path includes matrix validation, zero fill, collectives, gather, replica checks and row arithmetic; it is not an isolated SpMV FLOP measurement. Instrumented incomplete trajectories cannot establish complete-solver speed or accuracy. Existing source-ABI proofs and all old evidence remain unchanged.
