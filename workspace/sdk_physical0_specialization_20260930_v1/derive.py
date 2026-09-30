"""Exact local source specialization. No compiler, simulator or network actions."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re

H = Path(__file__).resolve().parent
R = H.parent
BASE = R / 'continuation_research_20260928/sdk_resident_pruned_v1/candidate-v1'
BASE_SHA = '316811350f0bdc109ab1a5a5a204e633ff8810e80ffd20d00453cbd30990f566'
PE_SHA = 'e7e7500831dcc311d7ad89f9e017e84cf13dcd57ca59e795e7ae30a3d47fc767'
PE = 'hypersparse_spmv/pe.csl'
SCHEMA = 'sdk-physical0-specialized-source-v1'
DEAD_FUNCTIONS = ('sign_flip', 'hq_add', 'hq_multiply', 'hq_tag', 'gather_chunk',
                  'begin_carry', 'compute_block', 'begin_west_receive',
                  'commit_and_return', 'complete_hq')
DISPATCH_OWNERS = ('compute_north_fn', 'compute_south_fn', 'compute_done',
                   'rx_east_task', 'rx_west_task', 'tx_west_task',
                   'tx_east_task', 'compute_local_task', 'zero_out_flags_and_data')
RESET_DELETIONS = (
    '    for (@range(u16, 241)) |i| { hq_packet[i] = HQ_POISON; }\n',
    '    hq_epoch = epoch;\n', '    hq_rx_armed = false;\n',
    '    hq_tx_armed = false;\n',
)


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def ident(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def lexical(code):
    def blank(m):
        return ''.join('\n' if c == '\n' else ' ' for c in m.group())
    return re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"', blank, code, flags=re.S)


def block_end(code, opening):
    clean = lexical(code)
    need(clean[opening] == '{', 'Opening brace')
    depth = 0
    for i in range(opening, len(clean)):
        if clean[i] == '{':
            depth += 1
        elif clean[i] == '}':
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError('Unbalanced source')


def functions(code):
    result = {}
    clean = lexical(code)
    for m in re.finditer(r'^(?:fn|task)\s+(\w+)\([^\n]*(?:\n[^{}]*)?\s*\{', clean, re.M):
        # Boundaries are found lexically, including multiline parameter lists.
        name = m.group(1)
        opening = clean.index('{', m.start())
        end = block_end(code, opening)
        need(name not in result, 'Unique function ' + name)
        result[name] = (m.start(), end, code[m.start():end])
    expected = re.findall(r'^(?:fn|task)\s+(\w+)\s*\(', clean, re.M)
    need(set(result) == set(expected), 'Every function parsed exactly')
    return result


def once(code, old, new=''):
    need(code.count(old) == 1, 'Unique exact edit: ' + old[:75])
    return code.replace(old, new, 1)


def project_function(name, code):
    if name in DISPATCH_OWNERS:
        needle = '    if (h_mode == 1) {'
        need(code.count(needle) == 1, 'One legacy prefix ' + name)
        at = code.index(needle)
        need(lexical(code[:at]).rstrip().endswith('{'), 'Dispatch is first statement')
        end = block_end(code, code.index('{', at))
        need(code[end:end + 1] == '\n', 'Dispatch newline')
        code = code[:at] + code[end + 1:]
    elif name == 'reset_hq':
        for text in RESET_DELETIONS:
            code = once(code, text)
    elif name == 'start_h':
        code = once(code, 'if (mode > 1 or epoch == 0', 'if (mode != 0 or epoch == 0')
        code = once(code, '    h_mode = mode;\n')
    return code


def call_contract(kernel):
    clean = lexical(kernel)
    calls = re.findall(r'\bspmv_mod\.(\w+)\s*\(([^;]+)\);', clean)
    need(calls == [('reset_hq', 'epoch_config[0]'),
                   ('start_h', '&x_tx_buf, &y_local_buf, epoch_config[0], 0')],
         'Only reset and literal physical0 launch are reachable from kernel')
    need('spmv_mod.begin_carry' not in clean, 'No ordered kernel entry')
    return calls


def transform(raw):
    need(ident(raw)['sha256'] == PE_SHA, 'Exact parent native source')
    old = raw.decode()
    funcs = functions(old)
    edits = []
    for name, (start, end, body) in funcs.items():
        if name in DEAD_FUNCTIONS:
            edits.append((start, end, ''))
        else:
            new = project_function(name, body)
            if new != body:
                edits.append((start, end, new))
    code = old
    for start, end, value in sorted(edits, reverse=True):
        code = code[:start] + value + code[end:]
    code = once(code, 'var h_mode: u32 = 0; // 0 ordinary SDK association, 1 canonical Kahan',
                'const h_mode: u32 = 0; // Qualified parallel Neumaier physical transport only')
    # Private declarations are now the only text left in these two intervals.
    start = code.index('var arith_left =')
    end = code.index('fn hq_error()')
    replacement = ('// Physical0 lifecycle and observed poison values remain live.\n'
                   'const HQ_RESET: u32 = 0;\nconst HQ_GATHER: u32 = 1;\n'
                   'const HQ_DONE: u32 = 8;\nconst HQ_POISON: u32 = 0xdeadbeef;\n'
                   'var hq_phase: u32 = HQ_RESET;\n\n')
    need(not functions(code[start:end]), 'Declaration interval has no surviving functions')
    code = code[:start] + replacement + code[end:]
    code = once(code, '// ORDERED-HQ-END', '// PHYSICAL0-LIFECYCLE-END')
    validate_native(old, code)
    return code.encode()


def validate_native(old, new):
    before, after = functions(old), functions(new)
    need(set(before) - set(after) == set(DEAD_FUNCTIONS), 'Only legacy functions removed')
    need(not (set(after) - set(before)), 'No new arithmetic or task functions')
    for name, (_, _, body) in after.items():
        need(body == project_function(name, before[name][2]), 'Live body unchanged: ' + name)
    clean = lexical(new)
    for name in ('hq_packet', 'hq_epoch', 'hq_rx_armed', 'hq_tx_armed',
                 'arith_left', 'arith_right', 'arith_result', *DEAD_FUNCTIONS):
        need(not re.search(r'\b' + name + r'\b', clean), 'No private legacy reference ' + name)
    need(re.findall(r'\bh_mode\b[^\n]*', clean) == [
        'h_mode: u32 = 0; ' + ' ' * len('// Qualified parallel Neumaier physical transport only'),
        'h_mode != 0 or !is_tx_north_reset_complete or !is_tx_south_reset_complete or'],
        'Constant mode and unchanged completion guard only')
    need('const h_mode: u32 = 0;' in clean, 'Physical mode compile-time constant')
    need(new.count('compensated_add(') == old.count('compensated_add('), 'Every Neumaier call preserved')
    need(new.count('@bind_local_task(') == old.count('@bind_local_task('), 'All shared task bindings retained')
    need(new.count('@get_input_queue(') <= old.count('@get_input_queue('), 'No new input traffic')
    return dict(surviving_functions=len(after), removed_functions=list(DEAD_FUNCTIONS),
                physical0_dispatches_removed=len(DISPATCH_OWNERS),
                live_function_projection_exact=True, exported_observations_preserved=True,
                proof_scope='Valid physical0 source semantics, not compiled or numerical equivalence')


def read_base():
    raw = (BASE / 'manifest.json').read_bytes()
    need(ident(raw)['sha256'] == BASE_SHA, 'Pinned parent manifest')
    manifest = json.loads(raw)
    actual = {p.relative_to(BASE / 'source').as_posix()
              for p in (BASE / 'source').rglob('*') if p.is_file()}
    need(actual == set(manifest['sources']) and len(actual) == 1009, 'Closed parent inventory')
    files = {}
    for name, pin in manifest['sources'].items():
        p = BASE / 'source' / name
        need(not p.is_symlink(), 'No source links')
        data = p.read_bytes()
        need(ident(data) == pin, 'Pinned parent file ' + name)
        files[name] = data
    call_contract(files['kernel.csl'].decode())
    return manifest, files


def prepare(output):
    need(not output.exists(), 'Exclusive fresh output')
    parent, files = read_base()
    old = files[PE]
    new = transform(old)
    files[PE] = new
    manifest = dict(parent)
    manifest.update(schema=SCHEMA, sources={n: ident(v) for n, v in sorted(files.items())},
                    specialization_parent=dict(path=BASE.relative_to(R).as_posix(), sha256=BASE_SHA),
                    native_module_identical_to_qualified_operator=False,
                    source_edit=dict(only_file=PE, removed_bytes=len(old)-len(new),
                                     other_files_identical=1008, ABI_changed=False),
                    source_reachability_proof=validate_native(old.decode(), new.decode()),
                    derivation_tool=ident(Path(__file__).read_bytes()), compiled_fit=False,
                    runtime_qualified=False, publication_claim=False)
    # Historical provenance is retained but the outer inventory is authoritative.
    manifest['requires'] = ['complete all-image compile and resource review',
                            'fresh dynamic and numerical qualification before any solution claim']
    output.mkdir()
    for name, data in files.items():
        p = output / 'source' / name
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('xb') as f:
            f.write(data)
    with (output / 'native.diff').open('x', newline='\n') as f:
        f.write(''.join(difflib.unified_diff(old.decode().splitlines(True), new.decode().splitlines(True),
                    fromfile='pruned-ABI28/' + PE, tofile='physical0-ABI28/' + PE)))
    with (output / 'manifest.json').open('x', newline='\n') as f:
        json.dump(manifest, f, indent=2, sort_keys=True, allow_nan=False)
        f.write('\n')
    print(json.dumps(dict(status='SOURCE_ONLY', files=len(files),
                          removed_bytes=len(old)-len(new), manifest=ident((output/'manifest.json').read_bytes()),
                          compiler_invocations=0, runtime_sessions=0), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=H / 'candidate-v1')
    prepare(parser.parse_args().output)
