"""Mechanical ledger correction and preserved-input check, no experiment."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def main():
    bindings = json.loads((HERE/'SOURCE_BINDINGS.json').read_bytes())
    for rel, pin in bindings['files'].items():
        path = ROOT/rel
        assert path.stat().st_size == pin['bytes'] and sha(path) == pin['sha256'], rel
    freeze_path = ROOT/'fsai_cho_feasibility_20260929_v1/FREEZE.json'
    assert sha(freeze_path) == '0baa24a2ea8dbc7716a62c53fe2aa1a11732c683188598ff7c161a595eb8f9ce'
    frozen = json.loads(freeze_path.read_bytes())['files']
    for rel, pin in frozen.items():
        assert sha(ROOT/rel) == pin, rel
    original = HERE/'SCHEDULE_SUMMARY.json'
    v1 = json.loads(original.read_bytes())
    variants = {}
    for name, variant in v1['variants'].items():
        rows = []
        for old in variant['per_owner_data_model']:
            row = dict(old)
            assert row.pop('input_output_witness_bytes') == 24
            old_total = row.pop('proposed_packed_total_bytes')
            row.update(input_middle_output_witness_two_actions_bytes=72,
                       output_y_bytes=12, private_join_payload_bytes=16)
            total = sum(value for key, value in row.items() if key != 'owner')
            assert total == old_total + 76
            row['proposed_packed_total_bytes'] = total
            rows.append(row)
        assert len(rows) == 35
        variants[name] = dict(per_owner_data_model=rows,
            maximum_proposed_packed_data_bytes=max(r['proposed_packed_total_bytes'] for r in rows))
    assert {k:v['maximum_proposed_packed_data_bytes'] for k,v in variants.items()} == dict(
        serial=7486, endpoint=1914, rectangle=3986)
    result = dict(status='PASS_MECHANICAL_V2_LEDGER_AND_PRESERVED_INPUTS',
        created_utc=datetime.now(timezone.utc).isoformat(),
        v1_summary_sha256=sha(original), script_sha256=sha(Path(__file__)),
        correction_note_sha256=sha(HERE/'MEMORY_CORRECTION_V2.md'),
        source_bindings_checked=len(bindings['files']), E2_freeze_entries_checked=len(frozen),
        E2_freeze_unchanged=True, additional_bytes_per_PE=76, variants=variants,
        native_compiled=False, native_fit=None, science_executed=False)
    with (HERE/'MEMORY_LEDGER_V2.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2); f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'variants'}))

if __name__ == '__main__':
    main()
