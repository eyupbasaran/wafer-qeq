# Read-only payload and producer callbacks

This module supplies filesystem callbacks to the separately reviewed ABI27
runtime contract. It creates no package, prospective trust binding, admission,
process, network connection or runtime. There is no command-line interface.

```python
with TreeReader(exact_absolute_payload_root) as payload:
    with MappedReader(exact_absolute_workspace_root, producer_pairs) as producers:
        result = contract.verify_package(
            payload.names, payload.read_blob, trust_raw, trust_sha256,
            producers.names, producers.read_blob)
    # Do not release/use result until both context exits have succeeded.
```

`TreeReader` records a closed file/directory inventory under one absolute local
root. `names` is an immutable tuple of canonical relative file paths.
`MappedReader(root, pairs)` accepts explicit `(alias, root_relative_path)` pairs;
its names are aliases. It inspects only those files and their directory ancestors,
without scanning unrelated workspace files. Both expose `read_blob(name)` and
`assert_unchanged()`. Context exit always performs the final checks, including
when the caller is already handling an exception. Readers become closed on exit.

Defaults and hard ceilings are 256 MiB per file, 512 MiB total declared file size,
4,096 files and 4,096 directories. Callers may lower each positive integer limit.
Each path has at most 64 components and 1,024 characters. The bounded byte total
is the inventory's unique-file total, not the number of repeated callback reads.
There are no retained file byte caches. Each read has a size-plus-one ceiling.

All root ancestors and selected descendants must be ordinary directories/files.
Symlinks, junctions, every other reparse point, hard-linked files, special files,
UNC/device roots and mapped remote drives are rejected. Relative names use ASCII
letters, digits, underscores, periods and hyphens with `/` separators. Dot paths,
empty components, device aliases, case-folded collisions and traversal are
rejected. Root names may contain spaces. The accepted root is not resolved
through a link. File identity includes device/inode, type/mode, Windows attributes,
size, modification/change timestamps and link count. Reads join path observations
to the opened handle before and after reading; tree exit rescans the closed census.
Unrelated changes outside a tree, or to unselected mapped workspace files, are
not treated as changes to selected producer bytes.

## Scope and race limitations

These checks detect observed metadata/identity changes and ordinary path swaps.
They do not lock an entire filesystem, prove global immutability or prevent a
privileged concurrent writer from changing and restoring bytes/metadata between
observations. On Windows there is no portable `O_NOFOLLOW` path-open primitive;
pre/post ancestor checks and opened-handle identity joins are used. On platforms
that expose `O_NOFOLLOW` and `O_NONBLOCK`, both are applied to the read-only open.
Every returned blob must still be hashed by the consumer against independently
frozen identities. The contract already does this. Do not reopen validated paths
later for packaging and assume these checks authenticate those later bytes.
Future packaging must bind the actual bytes it consumes and its own final census.

Tests use temporary synthetic fixtures only, block child processes/network, and
exercise ordinary files, races, bounds and path attacks. They neither inspect an
actual scientific payload nor create a trust binding. No test result is runtime
authorization, native execution evidence or numerical acceptance.
