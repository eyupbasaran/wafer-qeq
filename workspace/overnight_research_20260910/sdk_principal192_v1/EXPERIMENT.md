# SDK-derived native SpMV correctness on the preserved192-row slice

Prepared2026-09-09 22:59UTC. This replaces the planned full-water runtime as
the next qualification step; the frozen full-water SDK package remains
unlaunched and unchanged. The earlier1000PE custom operation timed out after
1,406,268 simulated cycles without numerical readback. Its900s bound was not
a supported completion estimate for the padded H2D/D2H volume.

Use exactly H[0:192,0:192] from the authenticated water3000 source, rounded
to FP32, and the same exact synthetic s/t vector bits as generic_spmv_v1.
This is an implementation diagnostic, not a physical192atom fragment.

Native8x8 layout, three input and output entries perPE. Matrix blocks24x24;
capacities200 nonzeros,24columns,24rows. All11 SDK-derived source files are
byte-identical to the reviewed full-water baseline. Native input ownership
is24*x+3*y+lane; output ownership24*y+3*x+lane. Host native input packing is
outside this correctness operation and is not a resident redistribution.

One compile at most180s; one conditional simulator session at most480s.
One SSH process, no automatic retry, no cleanup. Bounded runner750s,
SSH850s, absolute deadline05:00UTC. All numerical calls are s,t,s,t, with
fullmatrix echoes before/after and everyinput/outputchecked. The initial
three scalar metadata echoes precede the larger echoes, providing an earlier
observable milestone without dropping any check. All31rawcaptures retained.

Prospective exact acceptance: |captured FP32 - exact H32*x32| <= gamma34
times exact absolute-product sum, gamma34=34/(2^24-34). Source bound:
oneproduct+24localadds+oneN/Smerge+eightownerpartialadds. Independent source
audit found at most18actualterms perblock-row, eightcontributingblocks.
Every7180coordinate/coefficientbit and384exactdyadicreference independently
verified. Common productgrid>=2^-76 excludesunderflow; overflowchecked.

Offline gates: independentbundleauditPASS;12driver testsPASS;19root
orchestrationtestsPASS;7additionalindependentlauncheradversarialtestsPASS.
AllstoredELFs stillrequireactualstaticgate;768numericalvalues stillrequire
actualdevicecapture. No runtime result, timing improvement, solver readiness,
physicalhardware performance or novelty claim exists before those gates.

Freshlauncher hardening: package is file-backedstdin; SSHkeepalive10s/count2;
flushedbootstrapstderr milestones; regular-file explicitTarInfo streams;
90s post-run retrievalalarm; timeoutstatus/partialarchivealwayspreserved.
The prior transportstalled on anon_pipe_write; its deepercause isunproven.
