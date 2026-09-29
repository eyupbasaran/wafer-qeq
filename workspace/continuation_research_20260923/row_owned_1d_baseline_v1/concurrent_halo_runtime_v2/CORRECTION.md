# Controller-only v2 correction

The v1 operation never entered the SDK: its generated package/launcher contract used an 840-second outer bound while `remote_once.DETACHED_CONTRACT` retained 2040. Its exact `FAIL_PREFLIGHT`, zero-session receipt and successful ACK remain immutable.

This additive derivation sets the remote contract from the actual generated launcher contract, then uses a fresh v2 job and namespace. The immediately preceding, acknowledged v1 preflight failure is the custody predecessor; the original compiler receipt and additive initializer admission remain the scientific/source admission. No native source, input, driver, oracle, capture count, SDK bound, or acceptance gate changes.

The regression executes the actual generated lifecycle with a subprocess stub, reads its real package manifest, and feeds that manifest plus its four transport files to the unmodified remote transport validator and remote main. The old 2040 mismatch, wrong owner UID, and a tampered launch-intent digest must fail before the SDK stub. This repairs the prior test's omission: it had stubbed transport validation itself.

One new, explicit root-controlled operation is permitted after review, not an automatic retry. Bounds remain SDK 600 s / supervisor 780 s / outer 840 s, with the fixed 19:00 UTC deadline. No controller has been operationally prepared by this derivation or its synthetic tests.
