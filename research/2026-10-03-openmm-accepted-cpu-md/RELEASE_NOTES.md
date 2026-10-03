# Accurate OpenMM CPU charge solves and actual-MD work elision

Private, additive research checkpoint for 3 October 2026. The complete local
increment, including failures, is in the attached ZIP and file manifest.

The main positive result is accepted source-aware CPU acceleration over a
matched accurate homogeneous iterative control: three 19,200-electrode
continuous 48-fs mobile-MD pairs at 2.142–2.148x and three 1,200-electrode
continuous 1-ps pairs at 1.628–1.655x. Three salt-containing 1-ps pairs additionally
give 1.591–1.618x. Equal-width, zero-Thomas–Fermi electrodes at a symmetric1V
difference give 1.689–1.706x in three additional salt-containing1ps pairs.
Endpoint states match in all twelve retained pairs. Native gates remain
unchanged. These are short model-electrode trajectories, not equilibrium
materials predictions.

Three balanced shared-frame blocks accept27/27endpoints across the candidate,
accurate homogeneous control and frozen tolerance-tuned officialCG. The
candidate is2.099–2.122x faster than the matched accurate control and
4.340–4.393x faster than the tested official configuration in that separate
exposed-input comparison. The latter is not an MD or compiler-independent
speedup, nor a global solver ranking.

The checkpoint also preserves the practical tighter-official-control screens,
source patch stack, original stopping-contract/action/scheduling failures, and
the no-trace instrumentation boundary. It is not a peer-reviewed publication,
external replication or production-certified clean build. No public issue or
maintainer contact is created by this private archival Release.
