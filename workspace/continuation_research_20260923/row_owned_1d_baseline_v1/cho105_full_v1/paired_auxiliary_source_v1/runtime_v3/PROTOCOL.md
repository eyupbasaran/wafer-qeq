# ABI8 runtime v3: remote ELF pre/post parameter correction

Version 2 reached remote preflight but ran no SDK session. Both remote calls to
the real ELF helper still supplied the two source-geometry parameters; its exact
compiled metadata gate requires all five. This additive version changes exactly
those two arguments, retains the corrected local/driver checks, and uses a fresh
namespace/control/final-audit path. Version 2 and its failed receipt remain intact.

The local integration test must invoke actual generated remote.main using a copy
of the authenticated complete build/package. It loads the real packaged ELF and
CSR-initializer modules, performs their pre-runtime and post-runtime checks, and
reaches exactly one SDK-command stand-in. Only Linux ownership/process environment,
resources, SDK image identity, trace absence, and the nonexistent SDK execution are
mocked. No ELF/initializer method or answer is mocked. A second negative-control
package restores the old two-key arguments and must fail before that stand-in.

The stand-in writes only a syntactically valid driver result and bounded status;
it creates no numerical capture and establishes no native/scientific success.
All staging directories are marked DO_NOT_LAUNCH and retained. Operational
preparation is separate, requires the passed test capture, and remains root-owned.
All original inputs, readback fields, numerical criteria and clocks are unchanged.
