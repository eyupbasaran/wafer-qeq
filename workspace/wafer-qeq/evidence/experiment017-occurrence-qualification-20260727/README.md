# Experiment 017 synthetic occurrence qualification

Status: **PASS for the pre-C0 synthetic software gate only**.

This bundle freezes one synthetic parent/lift plan, its bound occurrence
receipt, and the output of the independent verifier. It contains no raw or
real chemistry data and cannot activate chemistry, compiler, Fabric
Simulator, performance, or WSE-3 claims.

## Reproduction

From the repository root:

```text
python tools/build_experiment017_chemistry_occurrence_synthetic_v1.py \
  --plan-output <bundle>/qeq-packing-parent-lift-plan-synthetic-v1.json \
  --receipt-output <bundle>/qeq-packing-occurrence-receipt-synthetic-v1.json

python tools/verify_experiment017_chemistry_occurrence_synthetic_v1.py \
  --plan <bundle>/qeq-packing-parent-lift-plan-synthetic-v1.json \
  --receipt <bundle>/qeq-packing-occurrence-receipt-synthetic-v1.json
```

Expected independent verification digest:
`cfc6b1716777fe93e25a78da39e1b7fd8f3ae15a964b5957d0e9fa9c32f72b0a`.

Expected metric tuple:

```text
atoms=9, possible pairs=36, logical pairs=4,
common-source pairs=3, common-neighbor triples=3,
suffix-source pairs=2, suffix-edge sum=4, fused sum=8
```

## Qualification record

Focused contract, pipeline, and adversarial hardening suite:
`68 passed, 1 skipped`. The skip is explicit: this Windows host did not grant
the privilege needed to create the test symlink. Ruff and `git diff --check`
passed.

Source SHA-256 bindings:

```text
0c2c2fb9d872499043110d5ba5e5721c1021e64d2272ceb2c03280490d4180b4  src/waferqeq_compiler/chemistry_occurrence_contract_v1.py
7e7da8a703e099aa2451acedc5d1413bfd4c6fa51004902ad776cb96f1ae006e  docs/paper/schemas/qeq-packing-parent-lift-plan-v1.schema.json
ae56d14c0eaf6508c1ed9fd2d0754ae5f3cce600875640757ce3e54529832819  docs/paper/schemas/qeq-packing-occurrence-receipt-v1.schema.json
b053e1e2ca85f9a79fd9449a41c6d4d0680e4f544787e3fee6cd3aac7418f7a7  tools/build_experiment017_chemistry_occurrence_synthetic_v1.py
f95c4346de528664129a04c82598749a3c6a1b6d6b2eebe9788e2919cd0f5503  tools/verify_experiment017_chemistry_occurrence_synthetic_v1.py
6a26f1631153937048992bacde4002a7ab27a6b092097b0eb8a1b199249fd434  tests/test_experiment017_chemistry_occurrence_contract_v1.py
73c81c1200cce85e272e459a78a89fc097565f115ccc71c85fde2d935f233c0a  tests/test_experiment017_chemistry_occurrence_pipeline_v1.py
58371e2321566f3bd18e4e90686977ba9108a7294ea049224503d8249e6c2267  tests/test_experiment017_chemistry_occurrence_hardening_v1.py
```

## Limits

Publication of the two generated names is exception-transactional but not
power-loss atomic across both names. This evidence directory is therefore
published as one same-volume directory rename only after its artifact
manifest and commit marker exist. Real activation remains fail-closed.
