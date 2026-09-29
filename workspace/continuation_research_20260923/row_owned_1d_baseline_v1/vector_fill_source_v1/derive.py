"""One isolated SDK-pattern fill change; source preview only, never compile/run."""
import argparse
import difflib
import hashlib
import io
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = HERE.parents[2]
PARENT = BASE / 'naive_hp_subphase_source_v1/candidate-v1'
PARENT_SHA = 'f8b1676b7cdabbecae0936ae4f26786a7f35a429f7df3cc4c7518197182caa76'
SDK = ROOT / 'sdk-examples-v2.10.0/benchmarks/benchmark-libs/stencil_3d_7pts/wse3/pe.csl'
SDK_SHA = '70254202cc17742aa1e2a798dc09a5b31022de6367d2e7d880e59da1a5ea0879'
SDK_COMMIT = '4866cf330333446cb5e529e10f36be4600d1df29'
FINAL = BASE / 'naive-hp-subphase-final-audit-v3/result.json'
FINAL_SHA = '9afe1fad7e78c5c223439ed41ee606981631ff994187f1a91c8419281ab1c3d1'
CLOCKS = FINAL.parent / 'local-clock-durations.npz'
CLOCKS_SHA = 'ad6668f9861153f229188e234d25dcae084d2cd11249b2c183acd74bd88d624a'
DECL = b'var global_q = @zeros([N]f32);\n'
ADDED = (b'// Synchronous SDK-pattern positive-zero fill before any exchange starts.\n'
         b'const global_q_fill_dsd = @get_dsd(mem1d_dsd, .{ .tensor_access = |i|{N} -> global_q[i] });\n')
OLD = b'        for (@range(u16, N)) |j| { global_q[j] = 0.0; }\n'
NEW = (b'        @load_to_dsr(dst, global_q_fill_dsd);\n'
       b'        @fmovs(dst, @as(f32, 0));\n')
PHASES = ('matrix_input_validation', 'precheck_ready_wait', 'zero_fill_owned_insert',
          'gather_wait', 'replica_echo_validation', 'naive_row_arithmetic', 'done_collective_wait')


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def authenticated(path, sha):
    raw = path.read_bytes()
    if identity(raw)['sha256'] != sha:
        raise ValueError('Identity: ' + str(path))
    return raw


def one(raw, before, after):
    if raw.count(before) != 1:
        raise ValueError('Exactly one source anchor')
    return raw.replace(before, after)


def derive():
    manifest = json.loads(authenticated(PARENT / 'manifest.json', PARENT_SHA))
    sdk = authenticated(SDK, SDK_SHA)
    if b'@load_to_dsr(dest_dsr_send, mem_y_z_buf_dsd);\n    @fmovs(dest_dsr_send, @as(f32,0));' not in sdk.replace(b'\r\n', b'\n'):
        raise ValueError('Exact synchronous WSE3 scalar-broadcast precedent')
    old = {p.relative_to(PARENT / 'source').as_posix(): p.read_bytes()
           for p in (PARENT / 'source').rglob('*') if p.is_file()}
    if len(old) != 1004 or {n: identity(b) for n, b in old.items()} != manifest['sources']:
        raise ValueError('Closed complete parent source inventory')
    kernel = one(old['kernel.csl'], DECL, DECL + ADDED)
    kernel = one(kernel, OLD, NEW)
    restored = one(one(kernel, NEW, OLD), ADDED, b'')
    if restored != old['kernel.csl']:
        raise ValueError('Only descriptor and fill replacement allowed')
    return old, dict(old, **{'kernel.csl': kernel})


def profile_review():
    final = json.loads(authenticated(FINAL, FINAL_SHA))
    raw = authenticated(CLOCKS, CLOCKS_SHA)
    if (final['status'] != 'PASS_NATIVE_NAIVE_HP_PROFILE_DIAGNOSTIC'
            or not final['all_results_acknowledged'] or not final['arithmetic']['all_3000_words_bitwise_equal']
            or final['profile']['archive'] != identity(raw)):
        raise ValueError('Accepted preserved diagnostic evidence')
    with np.load(io.BytesIO(raw), allow_pickle=False) as archive:
        if set(archive.files) != {'local_durations', 'local_total'}:
            raise ValueError('Closed profile archive')
        d, total = archive['local_durations'], archive['local_total']
    if d.shape != (25, 40, 7) or total.shape != (25, 40) or d.dtype != np.dtype('u8') or total.dtype != np.dtype('u8'):
        raise ValueError('All-owner local clocks')
    if np.any(d == 0) or not np.array_equal(d.sum(axis=2), total):
        raise ValueError('Adjacent local phase decomposition')
    stats = lambda a: {'min': float(np.min(a)), 'median': float(np.median(a)), 'max': float(np.max(a))}
    phases = {name: stats(d[:, :, k]) for k, name in enumerate(PHASES)}
    if phases != final['profile']['phases']:
        raise ValueError('Exact summary agrees with all-PE archive')
    return {'profile_final_identity': identity(authenticated(FINAL, FINAL_SHA)), 'clock_archive_identity': identity(raw),
            'owners': 1000, 'phases': phases, 'local_total_cycles': stats(total),
            'zero_fill_plus_owned_insert_fraction_of_same_PE_local_total': stats(d[:, :, 2] / total),
            'arithmetic_fraction_of_same_PE_local_total': stats(d[:, :, 5] / total),
            'cross_PE_clock_alignment_assumed': False, 'speedup_predicted': False,
            'instruction_count_inferred': False, 'instrumentation_overhead_measured': False}


def preview(output):
    old, new = derive()
    report = profile_review()
    meta = {'schema': 'row-owned1d-vector-fill-source-preview-v1', 'status': 'SOURCE_ONLY_NOT_COMPILED_NOT_RUN',
            'parent_manifest_sha256': PARENT_SHA, 'SDK_example_sha256': SDK_SHA, 'SDK_example_commit': SDK_COMMIT,
            'changed_sources': ['kernel.csl'], 'unchanged_source_count': 1003,
            'source_files': {n: identity(b) for n, b in new.items()},
            'abi_unchanged': True, 'matrix_and_layout_unchanged': True, 'all_validation_checks_unchanged': True,
            'all_timing_hooks_unchanged': True, 'arithmetic_unchanged': True,
            'new_data_array_bytes': 0, 'descriptor_and_code_fit_unknown': True,
            'native_execution': False, 'speedup_claimed': False,
            'source_inputs': {n: identity((HERE / n).read_bytes()) for n in ('derive.py', 'model.py', 'test_source.py', 'PROTOCOL.md')}}
    diff = ''.join(difflib.unified_diff(old['kernel.csl'].decode().splitlines(True), new['kernel.csl'].decode().splitlines(True),
        fromfile='qualified-scalar-fill/kernel.csl', tofile='vector-fill-preview/kernel.csl'))
    output.mkdir()
    (output / 'kernel.csl').write_bytes(new['kernel.csl'])
    (output / 'changes.diff').write_text(diff, encoding='utf-8', newline='\n')
    for name, value in (('manifest.json', meta), ('profile-review.json', report)):
        (output / name).write_text(json.dumps(value, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': meta['status'], 'manifest': identity((output / 'manifest.json').read_bytes())}))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True, type=Path)
    preview(p.parse_args().output)
