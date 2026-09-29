# Source-line attribution remains unavailable

The project-private pyelftools 0.33 installation was pinned to the published
wheel hash from [PyPI](https://pypi.org/project/pyelftools/0.33/). Neither existing
Python installation nor the VM was changed by the project-local installation.

Normal relocation-enabled reading of the preserved prior-pilot owner-519 object
failed with `ELFRelocationError('Unsupported relocation type: 6')`. Its machine
identifier is 248, which this reader reports as unknown. A separate read-only
check on the outlined owner-999 object produced the same error.

The reproducible owner-519 probe records 901 .debug_info relocations (487 of
type 6 and 414 of type 9), plus one type 9 .debug_line relocation. These are raw
metadata observations, not an interpretation of the relocation semantics.

No architecture substitution, skipped-relocation mode, external debug-file
following or speculative source-line attribution was used. No instruction bytes
were assigned to source lines. A successful capability-diagnostic process exit
must not be presented as successful DWARF decoding.

Two local tests passed. The bounded probe ran one process for 0.209 s, with known
termination and zero compiler/runtime/network activity. Result:
`probe-v1/result.json`, SHA-256
`3b344d1478234f4eeb5cea5cb414cc9771a91a4dd5c784227b14c7ab35a19beb`.

Next useful measurement: identify an SDK-supplied ELF/DWARF or disassembly tool
that understands the target, and inspect the already-preserved object files.
Verify the utility and its supported flags before invoking it. A future bounded
VM diagnostic would be a separate operation; this probe authorized no extra SSH
or compilation. Do not guess source attribution or select another optimization
on the basis of relocation counts alone.
