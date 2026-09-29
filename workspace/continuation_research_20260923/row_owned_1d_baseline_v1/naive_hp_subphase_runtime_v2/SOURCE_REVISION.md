# Final deferred source revision

`generation-v1` and `derivation.json` preserve the first local source-generation
event. After the actual CHO ABI6 v2 control path was confirmed, the still-unlaunched
outer draft and its deterministic derivative were updated to use the additive
`naive_hp_subphase_compile_v2` adapter. Neither native source nor inner driver,
raw decoder or numerical oracle changed. No operational controls existed.

The current source passes all12 synthetic inner-session tests in `tests-v2` and
all4 outer/finalizer tests in `outer-tests-v2`. The preparation gate binds those
captures, not the earlier tests. Every current generated source was checked
against the deterministic derivative. Prior captures and v1 files are preserved.

Current SHA-256 identities:

- `derive.py`:8fc683344ea98206c802406139c022a3c06cfd5df3460babf161e30973f36c48
- `prepare_outer.py`:4b758d8b00ebd039ff009695af1cb08d9050a0ee5bd9541b8577a3e9c5f53b2a
- `finalize_outer.py`:d018ba410ce5ceee9a7397a1d395b4094517019e83fe29bc82d299de7f592c2e

The compile wrapper is
`../naive_hp_subphase_compile_v2/derive.py`, SHA
ddf4082f129157fd5448fa6cc69b3101563c8c8ca1b2203563e1e64f32300df8.
Its only eligible predecessor is the actual closed and acknowledged CHO ABI6 v2
runtime. Actual receipt values remain unknown; no placeholder is a valid gate.
