# Actual ABI28 static review

`audit.py` reads only local retrieved evidence. It imports authenticated earlier
ELF inspection functions, but parses every actual new build image afresh. It
does not copy an earlier PASS, assemble runtime admission, invoke a compiler,
or use the two-H checkpoint input fixture.

After actual successful retrieval, provide the exact compile receipt hash:

```
python -B audit.py --compile-root ../../sdk_resident_compile_v1 \
  --receipt-sha256 ACTUAL_SHA --output result-v1
```

Run from this directory or use explicit absolute paths. Output must be a fresh
direct child directory of this tool directory. It verifies actual compile
custody and all source/build hashes, parses 1000 compute images and 9000 matrix
objects, replays source ownership, and checks both sections and PT_LOAD extents
against the 48128-byte ceiling. ACK remains a separate root-owned action.

If the retrieved operation failed, use `--diagnose-failure` and a different
fresh result directory. It records retained ELF section sizes, largest symbols,
and exact initializer-based owner attribution where available. Missing failed
PE images are not inferred from surviving images. It never authorizes retry.

The tests use one old image solely as a parser regression fixture, test a
mutated initializer and source inventory, and reject missing-image and reserve
violations. Such tests do not establish ABI28 fit. The status names deliberately
separate static stored-image review from runtime, stack, numerical, and complete
QEq acceptance.
