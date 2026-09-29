# Reviewed syntax correction to standalone timing wrapper

V1 is preserved. Its solecompiler invocation failed while parsingpe_timing.csl49,
which used Python-style`not`. No runtime was requested. Compiled native CSL
sources demonstrate unary`!` at hypersparse_spmv/pe.csl694,716,740,etc.

V2 changes exactlythree negations across twolines to`!`, with a freshremote
namespace. Driver,layout,allreduce,ELFhelper,protocol,clockbounds andinputs are
byte-identical tov1. Runner/launcher change onlyremote namespace identity.
Seev1/SEMANTICS.md andv1/EXPERIMENT.md forprevious complete review andbounds.

This is a manuallyreviewed correction, not an automatic or within-operation
retry. Onecompile120s, conditionaloneruntime120s,threeepochs2x2, noSpMV or
physicalhardware. Preservefailure/partialraw; nocleanup orpriorfilemodification.
