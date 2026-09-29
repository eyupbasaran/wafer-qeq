# Compiler diagnostic options

Reviewed 2026-09-14. Research only: no compiler, simulator, VM connection, or source modification was performed for this note.

## Evidence boundary

The current [Cerebras installation guide](https://sdk.cerebras.ai/installation-guide) names SDK 2.10.0 and includes `cs_readelf`. The [official examples repository](https://github.com/Cerebras/sdk-examples#branches) identifies `rel-sdk-2.10.0` as the matching examples tag and warns that compatibility across releases is not guaranteed. Public documentation therefore informs candidate options; the installed build still needs explicit verification.

Locally read `compiler-help-v1/compiler-help.stdout` (SHA-256 `94c58b7542c076d189ec30e9cd35d2584bf35936903ae829cbf50c7ee09b4b71`). This is front-end help, which states that unrecognized options are forwarded to `cslc-driver`. It does not enumerate all backend options. Root owns the installed backend inspection.

## Selected processing elements

No selected-PE or coordinate-filter option appears in the current [compiler reference](https://sdk.cerebras.ai/csl/csl-compiler). `--fabric-dims` and `--fabric-offsets` describe fabric bounds and placement, not a compile filter.

The [layout builtin contract](https://sdk.cerebras.ai/csl/language/builtins#%40set_tile_code) requires one `@set_tile_code` call for every coordinate inside the rectangle. Omitting 999 assignments from our 40-by-25 layout is invalid.

If installed backend help provides no supported filter, a separate layout assigning minimal stub code to non-target coordinates is a possible diagnostic, not an equivalent executable. Preserve the selected PE's original parameters, matrix initializer, coordinates, rectangle dimensions, and imported library configuration. Merely shrinking the rectangle can change root/edge specialization and invalidate a memory comparison. A successful one-PE diagnostic never qualifies the complete layout.

## Failed-link artifacts

The [compiler reference](https://sdk.cerebras.ai/csl/csl-compiler#--verbose) documents `--verbose`:

> Prints information about each compiler phase and additional diagnostics if linking fails.

It documents `-o` for build artifacts, but promises neither retained object/LLVM IR/link-map files after failure nor a retention switch. `-g0` suppresses debug information; it is not documented as reducing resident code/data. `--max-parallelism` controls build workers, while `--max-inlined-iterations` is an expansion limit that can fail compilation. Neither is an established resident-memory optimization.

The preserved local front-end source `halo_transport_prototype_20260909/v1/compiler-inspection-v1/000-cslc` returns the driver's nonzero status without subsequent cleanup. Its `persist_dir` naming concerns output/JSON paths. This does not prove that backend temporary files survive. Obtain exact backend help and inspect existing failed-build files before considering another compile. Do not borrow LLVM/Clang flags without installed CSL support.

## Controlled noinline ablation

The current [CSL syntax reference](https://sdk.cerebras.ai/csl/language/syntax#noinline) explicitly documents `noinline fn`:

> Adding the `noinline` keyword to a function definition prohibits that function from being inlined at callsites.

It cannot be combined with `inline` or storage classes. Removing an existing `inline` keyword is weaker: ordinary functions remain subject to compiler choices. Explicit inline expansion can increase binary size. This establishes a valid candidate syntax, not support in our exact installed build or a guaranteed saving.

After measuring the failed pilot against a matching small baseline, consider a fresh, single-variable compile-only ablation on repeated pilot helper bodies. `pilot_add`, `pilot_mul`, and `pilot_reduce` are concrete candidates in `pilot_math.csl`; select one based on emitted-code evidence. Keep all arithmetic order, checks, arrays, callbacks, and qualified native modules unchanged. Never apply this broadly to callbacks or imported modules as a first experiment.

Compare allocated code/data, remaining headroom, and call/stack implications. Additional calls can increase runtime and stack needs even when static text shrinks. Any later runtime requires the full layout memory gate and numerical/protocol validation; the ablation alone supports only a compiler-memory conclusion.

## Recommended sequence

1. Read the exact installed `cslc-driver` help and inventory preserved failed-build artifacts.
2. Use a supported PE filter if documented there; otherwise explicitly qualify a diagnostic stub layout.
3. Measure unchanged pilot and matching baseline before changing inlining.
4. Test one justified `noinline` change in a fresh namespace, with no simulator invocation.

## Installed backend and wrapper follow-up

The installed backend's complete `--help-hidden` was subsequently captured in `backend-hidden-help/compiler-help-v1/compiler-help.stdout`, SHA-256 `2eb89f857445b2cf74842ea6d985d76f7f9af6fc66dd8fffb4bf9b5bcf9a02a1`. Its result records exit zero, zero compiles, and zero runtime sessions. The backend path is `/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver`.

No coordinate-list/filter or object/IR/save-temporaries/link-map retention option appears. `--single-pe` does appear, with restrictions involving fabric dimensions and separate compilation; it is not described as selecting original coordinates from an unchanged multi-PE layout. Separate-compilation modes are explicitly experimental and unsupported. `--verbose` and `--max-parallelism` are confirmed. The paired diagnostic can retain the full 40-by-25 rectangle with four real PEs and stubs elsewhere; it must never be run as a solver.

The complete helper scripts are preserved inside workspace-relative `halo_transport_prototype_20260909/v1/host-inspection-v1/stdout.txt`. Re-extracting their exact text in memory and hashing confirms:

- Host `cs_python`: second Bash script, 881 bytes, SHA-256 `62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6`.
- Host `cslc`: first Bash script, 413 bytes, SHA-256 `e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3`.
- In-container front end: `halo_transport_prototype_20260909/v1/compiler-inspection-v1/000-cslc`, SHA-256 `2d903209146ed98b90ad324ce8cb27b62f5f36020536198d65556c90acc0b94d`.

The authenticated `cs_python` uses `singularity exec`, binds the working directory, passes `-C`, and explicitly binds `${TMPDIR:-/tmp}:/tmp`. The host shell expands that bind before container environment cleaning. A fresh namespace-local host `TMPDIR` therefore routes container `/tmp` there without relying on host `TMPDIR` surviving inside. Child Python can explicitly set the compiler subprocess's `TMPDIR=/tmp`; no environment bridge is required. Use a path without whitespace, commas, or colons because this bind expansion is unquoted.

The wrapper neither filters nor translates `APPTAINERENV_TMPDIR` / `SINGULARITYENV_TMPDIR`. Their handling belongs to the engine and is not proven by these wrapper bytes. Do not assume plain host `TMPDIR` propagates under containment. `APPTAINER_TMPDIR` is a distinct setting, not this explicit application `/tmp` bind. The host `cslc` delegates to `sdk_debug_shell`, so its behavior cannot be inferred from `cs_python`.

Routing temporary files into the namespace does not prevent compiler cleanup. A bounded read-only live collector may preserve coherent ET_REL snapshots before cleanup, with stable metadata and duplicate-read hash checks. Such a snapshot is not proof that the compiler would never subsequently modify the original file; retain that evidence boundary.

No undocumented flag is proposed by this note.
