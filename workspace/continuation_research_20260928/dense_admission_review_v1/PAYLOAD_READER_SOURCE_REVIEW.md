# Independent filesystem-reader review

28 September 2026. **GO for the exact source below**, with the documented
consumer-hash and observed-race limitations. No blocking source issue found.
This review does not qualify a real payload, future runtime or scientific result.

| File in `dense_payload_reader_v1` | SHA-256 |
| --- | --- |
| `reader.py` | `d15fc55f563180a4e4fbd7fa09ee814c9159351d8ed49f86f339d4488b3916b6` |
| `test_reader.py` | `346ef70cde3146b391d693a7f0b7e9f577b64e852fbe5adcd1ab688931d9f525` |
| `test_reader_v2.py` | `f33df49650b0253d13eec1129f15dd050600b6f48aae86cbe228183bbf7a5778` |
| `README.md` | `03d9001dcfc4742b0d797d31a7333039b5eeb62ea25e485f6ac3cbd89f873469` |

All four files were read completely and their hashes checked. The author's
preserved v2 result, SHA
`37c2f882e7eb1209af44c302706e165f63259cee3d2e3a01ae1f0651392d79e9`,
records one terminated Windows process, exit zero and 0.307617 seconds. Its
stderr confirms 33 tests passing, zero skips. This reviewer inspected the
source and captures without invoking the reader, tests, scientific payload or
runtime contract.

## Findings

- Root and ancestor checks reject links/reparse points before selected files
  are read. Relative names are restricted and bounded; traversal, alternate
  streams, device aliases and case-folded collisions are rejected. On Windows,
  UNC/device roots and mapped network drives are refused.
- Each file read joins the frozen path metadata to the actual opened handle,
  checks both before and after the bounded read, closes the handle, then checks
  the ancestor chain and path again. Size-plus-one reading detects short/grown
  files; the descriptor is closed on failure.
- `TreeReader` records and rechecks full file/directory closure, including empty
  directories. `MappedReader` authenticates only explicitly selected aliases
  and paths while checking their ancestors; unrelated workspace changes are
  permitted. Duplicate observed mapped file identities and hard-linked files
  are refused.
- Context exit repeats checks even when the caller is already failing, and
  closes the reader. The caller must defer accepting the result until both
  payload and producer contexts have exited successfully.
- Actual Windows synthetic tests cover ordinary and read-only file
  `lstat/open/fstat` identity joins, hard links, same-size replacement,
  directory rename/recreation, post-read replacement and exit-time mutations.
  The added tests address the reviewer-requested gaps without changing the
  reader source. Reparse/symlink/special-file cases use modeled metadata rather
  than privileged link creation.

## Integration limits

Linux/POSIX use has source review only; no Linux test process was run here.
The source applies available `O_NOFOLLOW`/`O_NONBLOCK` flags and uses ordinary
descriptor/stat operations, but this review is not a claim of observed Linux
execution. Windows uses pre/post path checks plus handle identity because it
lacks the same portable no-follow open flag.

Metadata checks do not defeat a privileged writer that restores bytes and
metadata between observations. Every returned blob must be hashed against
independent frozen identities. The reader has no byte cache: packaging must
use and authenticate the bytes it actually consumes, not later reopen paths
and assume an earlier validation covers those reads. Bounds apply to declared
unique-file sizes, not cumulative bytes across repeated callbacks.

The reader grants no trust, package or runtime authority. Future integration
must preserve the independent producer pins, exact scientific/envelope census,
immutable trust bytes and final consumed-byte custody. No global filesystem
immutability, native execution or numerical acceptance is established here.
