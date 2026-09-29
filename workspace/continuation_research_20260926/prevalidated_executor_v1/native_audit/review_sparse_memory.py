"""Read-only exact new sparse compute-PE memory join; no instruction comparison."""
import json
from pathlib import Path
from review_memory_code import HERE, ident, need, read, elf, stats


def main():
    experiment = HERE.parent
    root = experiment / 'sparse_compile_v1/retrieval-v1/retrieved'
    admission_raw = read(experiment / 'sparse-compile-admission-v1.json')
    need(ident(admission_raw)['sha256'] == '08f6fca7a4757731661a61bb94f12b3a37481916ac5074230dca36eb4492af71', 'Explicit actual sparse admission SHA')
    admission = json.loads(admission_raw)
    need(admission['status'] == 'PASS_ACTUAL_COMPILE_ADMISSION' and admission['arm'] == 'sparse'
         and admission['source_manifest_sha256'] == '5644f33dafcd8c440eda0060fc3b00236daff963e2803eb14c5b23c99633bc18'
         and admission['all_initializers_verified'] is True and admission['compile_ack_verified'] is True, 'Admitted exact sparse source')
    receipt_raw = read(root / 'retrieval-manifest.json')
    need(ident(receipt_raw)['sha256'] == admission['compile_receipt_sha256'], 'Actual compile receipt')
    receipt = json.loads(receipt_raw)
    def doc(name):
        raw = read(root / name)
        need(ident(raw) == receipt['files'][name], 'Receipt-pinned ' + name)
        return json.loads(raw)
    memory = doc('memory.json')
    loads = doc('load-headroom.json')
    proof_raw = read(experiment / 'sparse-elf-audit-v1/result.json')
    need(ident(proof_raw)['sha256'] == admission['initializer_replay_result_sha256'], 'Actual initializer replay identity')
    proof = json.loads(proof_raw)
    need(proof['status'] == 'PASS_ALL1000_EXACT_OPERATOR_ELF_INITIALIZERS' and proof['arm'] == 'sparse'
         and proof['compute_images'] == 1000 and proof['initialized_objects_checked'] == 11000,
         'Complete sparse initializer proof')
    need(proof['candidate_manifest']['sha256'] == admission['source_manifest_sha256'], 'Proof source identity')
    need(len(proof['images']) == 1000 and {p['owner'] for p in proof['images']} == set(range(1000)), 'Exact 1000-owner bijection')
    m = {row['file']: row for row in memory['images']}
    l = {row['file']: row for row in loads['images']}
    rows = []
    for image in proof['images']:
        filename = image['file']
        raw = read(root / 'build' / filename)
        pin = ident(raw)
        need(pin == {k:image[k] for k in ('bytes','sha256')} == {k:m[filename][k] for k in ('bytes','sha256')}
             == receipt['files']['build/'+filename] == admission['build_inventory'][filename], 'All exact ELF identity joins')
        sections, _functions, low_load = elf(raw)
        selected = {k:v for k,v in sections.items() if v['flags'] & 2 and v['bytes'] and v['address'] < 49152}
        low_end = max(v['address']+v['bytes'] for v in selected.values())
        need(low_end == m[filename]['low_memory_end'] and low_load == l[filename]['max_low_load_end'], 'Actual section and PT_LOAD endpoints')
        rows.append(dict(owner=image['owner'], file=filename, **pin, low_memory_end=low_end,
                         max_low_load_end=low_load, text_bytes=sections['.text']['bytes'],
                         data_bytes=sections['.data']['bytes'], bss_bytes=sections['.bss']['bytes']))
    summary = dict(status='PASS_LOCAL_SPARSE_COMPUTE_MEMORY_JOIN', compute_owners=1000,
                   excluded_SDK_helpers=sorted(set(m)-{row['file'] for row in rows}),
                   compute_low_memory_end=stats(row['low_memory_end'] for row in rows),
                   compute_low_load_end=stats(row['max_low_load_end'] for row in rows),
                   compute_text_bytes=stats(row['text_bytes'] for row in rows),
                   compute_data_bytes=stats(row['data_bytes'] for row in rows),
                   compute_bss_bytes=stats(row['bss_bytes'] for row in rows),
                   minimum_headroom_below_48KiB=49152-max(row['max_low_load_end'] for row in rows),
                   minimum_headroom_below_reserved_48128_boundary=48128-max(row['max_low_load_end'] for row in rows),
                   admission=ident(admission_raw), receipt=ident(receipt_raw), initializer_proof=ident(proof_raw),
                   native_runtime_executed=False, complete_solver_memory_proven=False,
                   owners=rows, source_identity=ident(read(Path(__file__))))
    output = HERE / 'SPARSE_MEMORY_REVIEW.json'
    with output.open('x', encoding='utf8') as stream:
        json.dump(summary, stream, indent=2, allow_nan=False)
    print(json.dumps({k:v for k,v in summary.items() if k != 'owners'}, indent=2))
    print('OUTPUT_IDENTITY ' + json.dumps(ident(read(output))))


if __name__ == '__main__':
    main()
