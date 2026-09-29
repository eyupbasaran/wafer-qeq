# Native principal192 row-scratch source review

The approved source-only patch is complete in the fresh `source` tree. No driver, runner, launcher or prior artifact was edited. Eleven files are present; ten are byte-identical to the frozen native192 source inventory. The only changed file is `benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl`, 80,411 bytes, SHA256:

`c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3`

The complete eleven-file hash/size inventory is in `review/source-tests-v2/result.json`.

## Exact diff

Four marked regions contain the change:

1. Two separate 24-u16 row scratch arrays and their memory DSDs.
2. One shared bounds predicate and separate west/east scalar-copy helpers.
3. West TX state1 row transfer, using the west scratch prefix.
4. East TX state1 row transfer, using the east scratch prefix.

The original row-header transfers, all f32 value-transfer code, both receiver tasks, numerical reductions, reset/completion logic, callbacks, queue/UT/DSR assignments and routes are unchanged. Each direction still sends its original length, then rows, then values. The old original row-offset metadata remains intact and continues to govern its f32 value source.

The zero-length coach keeps the original activation/return path and performs no copy or payload transfer. For nonempty copies, buffer identity is checked before indexing its offset array. The helper then checks negative offset, capacity and the widened unsigned offset-plus-length sum before indexing source/scratch. A failed guard returns false; the task asserts and returns without constructing or dispatching that payload DSD. It is a failed, possibly non-completing qualification, not a silently skipped successful coach.

## Bounds and lifetime

The mapping is west0→west, west1→north, east0→east and east1→south. Copies preserve row order exactly and transmit only the active prefix. Unused scratch tail words are not sent and need no initialization for this patch.

Each direction's row send is followed by its existing value-transfer callback. Only state4 releases the original receive buffer and advances to another coach. The next copy for that direction therefore cannot overwrite a live scratch send. Separate directional arrays prevent simultaneous west/east tasks from sharing scratch storage. Receive tasks never access scratch. Each scalar loop is bounded by the active length, at most24 for this fixture, and does not wait for a remote event.

The patch adds 96 declared array bytes per PE plus two descriptors and possible code/alignment/spill effects. No compiled static fit, physical base alignment or runtime stack property follows from this count. Copy overhead must be included in any later timing of this baseline.

## Local verification

Seven tests passed in `review/source-tests-v2`:

- Original source and complete eleven-file custody against the prior package manifest; ten unchanged files.
- Exact reversal of the four patch regions and their two added blank separators recovers every original source byte and SHA256 `1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472`.
- Unchanged f32 transfer bodies and unchanged source outside the allowed regions.
- Exact four source-buffer mappings and widened guard formula.
- One direction-specific row send using the original UT/callback/priority and offset-zero scratch DSD.
- All 1,300 valid capacity24 direction/buffer/offset/length model cases, including zero length and full prefixes.
- Sixteen invalid/overflow-prone metadata cases rejected before any model source access.

The first local test capture, `source-tests-v1`, is preserved. Its two reversal assertions failed because the test initially omitted removal of two blank separators introduced with the source regions. The test was corrected narrowly; the device source did not change between those captures. Both the failed and passing evidence remain available.

These tests prove a scoped source transformation and scalar-copy model, not CSL code generation or device correctness. Independent source review, fresh compile/static gate and all four native `s,t,s,t` numerical calls remain the next required checks. No source change is planned after freeze unless a concrete review finding requires a fresh revision.
