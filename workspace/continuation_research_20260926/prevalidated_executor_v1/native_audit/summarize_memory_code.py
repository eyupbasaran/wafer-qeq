"""Join the retained comparison to actual admissions; emit a compact summary."""
import json
from pathlib import Path
from review_memory_code import HERE, WINDOW, CASES, ident, need, read


def function(source, name):
    start = source.index('fn ' + name + '(')
    end = source.index('{', start) + 1
    depth = 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[start:end]


def main():
    raw = read(HERE / 'MEM_AND_CODE_REVIEW.json')
    full = json.loads(raw)
    sources = {}; joins = {}
    for label, field, admission_path in [
        ('old_checked_dense', 'old', WINDOW / 'dense-natural-compile-admission-v1.json'),
        ('new_prevalidated_dense', 'new', HERE.parent / 'dense-compile-admission-v1.json')]:
        root, proof_path, expected_manifest = CASES[label]
        admission_raw = read(admission_path)
        admission = json.loads(admission_raw)
        proof_raw = read(proof_path)
        need(admission['status'] == 'PASS_ACTUAL_COMPILE_ADMISSION' and admission['arm'] == 'dense'
             and admission['all_initializers_verified'] is True and admission['compile_ack_verified'] is True,
             'Actual successful compile admission')
        need(admission['source_manifest_sha256'] == expected_manifest
             and admission['initializer_replay_result_sha256'] == ident(proof_raw)['sha256'],
             'Actual admission binds this candidate and initializer proof')
        need(admission['compile_receipt_sha256'] == ident(read(root / 'retrieval-manifest.json'))['sha256'],
             'Actual admission binds compile receipt')
        for owner, row in full[field]['owners'].items():
            need(admission['build_inventory'][row['file']] == {k: row[k] for k in ('bytes', 'sha256')},
                 'Every compute ELF also joins actual admitted build')
        kernel = read(root / 'source/kernel.csl')
        need(ident(kernel) == admission['source_inventory']['kernel.csl'], 'Actual admitted source kernel')
        sources[field] = kernel.decode()
        joins[field] = dict(admission=ident(admission_raw), initializer_proof=ident(proof_raw),
                            kernel=ident(kernel), candidate_manifest_sha256=expected_manifest)
    names = ['regular', 'checked', 'fp_add', 'fp_sub', 'fp_mul', 'complete_rows',
             'finish_gather', 'transport_finish', 'transport_reset']
    equal = {name: function(sources['old'], name) == function(sources['new'], name) for name in names}
    need(all(equal.values()), 'Exact source H arithmetic and dynamic transport checks preserved')
    size_changes = {}; address_changes = {}
    for owner in map(str, range(1000)):
        old = full['old']['owners'][owner]['functions']
        new = full['new']['owners'][owner]['functions']
        need(set(old) == set(new), 'Same emitted nonzero function symbol set')
        for name in old:
            if old[name]['bytes'] != new[name]['bytes']:
                size_changes.setdefault(name, []).append(new[name]['bytes'] - old[name]['bytes'])
            if old[name]['address'] != new[name]['address']:
                address_changes[name] = address_changes.get(name, 0) + 1
    wanted = ['barrier_done', 'exchange_stage_task', 'exchange_send_task', 'exchange_recv_task', 'begin_epoch']
    summary = dict(status='PASS_COMPUTE_ONLY_MEMORY_AND_ADMISSION_JOIN',
                   comparison_file=ident(raw), actual_admission_joins=joins,
                   source_functions_byte_equal=equal,
                   function_size_changes={k: dict(owners=len(v), minimum_delta=min(v), maximum_delta=max(v)) for k,v in size_changes.items()},
                   selected_emitted_functions={k: full['comparison']['function_summaries'][k] for k in wanted},
                   scalar_comparison={k:v for k,v in full['comparison'].items() if k != 'function_summaries'},
                   old={k:v for k,v in full['old'].items() if k not in ('owners','evidence')},
                   new={k:v for k,v in full['new'].items() if k not in ('owners','evidence')},
                   identical_H_machine_instructions_proven=False, speed_prediction=False,
                   source_identity=ident(read(Path(__file__))))
    output = HERE / 'MEM_AND_CODE_SUMMARY.json'
    with output.open('x', encoding='utf8') as stream:
        json.dump(summary, stream, indent=2, allow_nan=False)
    print(json.dumps(dict(status=summary['status'], output=ident(read(output)),
                          actual_admission_joins=joins, function_size_changes=summary['function_size_changes'],
                          source_functions_byte_equal=equal), indent=2))


if __name__ == '__main__':
    main()
