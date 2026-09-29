# Failure diagnostics: source-backed options, no invented flags

The complete preserved installed `cslc-driver --help-hidden` has SHA256
`2eb89f857445b2cf74842ea6d985d76f7f9af6fc66dd8fffb4bf9b5bcf9a02a1`.
Its captured driver directory is
`/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin`, matching
the directory of E3c's pinned front end. The prior capture says exit zero,
zero compiles and zero simulator sessions. This phase read local copies only.

Confirmed options include `--verbose` (alias `-v`), `--max-parallelism`, and
`--dump-dsr-alloc-graph`. No object/IR/save-temporaries/link-map retention option
is listed. `--single-pe` is not a full-layout substitute and experimental
separate compilation is not admitted. Neither changes this candidate.

The prospective one-shot full-image compile may add **only `--verbose`** for
diagnostics while retaining the existing geometry, architecture, optimization
defaults and max-parallelism=2. It must preserve complete bounded stdout,
stderr, output tree, process/custody records and any surviving artifacts.
Verbose output does not guarantee an object or map.

The exact SDK image and helper must be verified again if a future window is
authorized. E3c used image SHA256
`4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a`
and `cs_python` helper SHA256
`62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6`.
The historical wrapper binds host `${TMPDIR:-/tmp}` to container `/tmp`.
**E3c already set a namespace-local TMPDIR**; merely setting it again is not
a newly solved retention mechanism. Container environment and backend cleanup
still matter. E3c returned no ELF/object/map, and that fact stays unchanged.

A live read-only ET_REL collector could separately be designed with exact
namespace containment, limits, no symlink following, stable double reads and
hashes, but is **not implemented or admitted in E3d**. Such a collector must
never interfere with compilation, and copied snapshots would not prove the
compiler never modified the originals later. Do not add one opportunistically
to a launched job or infer its success from TMPDIR routing.

If a future compile fails without object/map artifacts, preserve the failure
and record exact overflow / owner attribution as unknown. Do not retry just
to obtain diagnostics. Local help and its original result, plus the historical
compiler-options note, are explicit publication dependencies.
