# Horizontal diagnostic parser

Run after the one launched operation has fully returned and extraction has finished:

```powershell
python -B overnight_research_20260910/sdk_principal192_horizontal_diagnostic_v1/review/parse_horizontal_log.py --output overnight_research_20260910/sdk_principal192_horizontal_diagnostic_v1/review/actual-horizontal-report-v1
```

The output directory must be fresh. Package SHA-256 is pinned to the launched 110,828-byte archive `57bc070cc00e8296b152e11d5e21a5e2a85562cf2725ac879f23e0f5cef667dc`; a supplied `--package-sha` must equal that pin. PE source is pinned to `1e8bb20d9da9ee6497fc5dc77ee5c3cb22ec2875608f9aab3fd06843cad76fa0`. The prior package-custody implementation is imported only after its complete file hash matches its preserved pin. It authenticates package members, launch intent/status, retrieved archive inventory and local extracted bytes, preservation inventory, exact first-vector fixture, and source/arrays identity.

Both `QEQPH` and `QEQHC` use one shared per-PE sequence. The parser preserves every recognized, malformed and unparsed line, without reconstructing globally atomic print order. It checks stage/count/buffer prefixes, received/sent lengths and offsets against the exact authenticated row dictionaries, and adjacent TX-header-launch/RX-header-completion pairs in FIFO order. Partial pairs are reported as partial rather than failures. A matched TX header does not prove the following transfer completed, and the event log does not replace numerical output validation.

`OBSERVED_HORIZONTAL_CONTRACT_MISMATCH` means a logged count, buffer, stage, length or offset conflicts with the source-derived protocol model. It is distinct from `LOG_CONTRACT_ERRORS`, which means format or sequence evidence is unreliable. Neither means a hardware root cause has been proved. Even `COMPLETE_PROTOCOL_EVENT_SETS_OBSERVED` is a protocol-event result, not a numerical or timing result.

Local tests cover complete4,720-record logs, valid partial prefixes, changed neighbor headers, unknown/pre-header length, count/buffer/offset violations, repeated/missing stages, shared-sequence duplication, malformed/interleaved prints, both cap-marker families, coordinate/sequence/family/UTF-8 errors, the preserved custody-helper pin, and an independent explicit sparse-coach forwarding model. `parser-tests-v1` records their exact outcome and source hashes.
