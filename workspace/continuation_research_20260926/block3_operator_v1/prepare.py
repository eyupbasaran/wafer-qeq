"""Prepare an uncompiled three-word-block arm; preserve the native kernel bytes.

The descriptor allocation remains 203 triples, as in the word-level control.
Only compiled initialization and compact-buffer extents change. No SDK/network.
"""
import argparse
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
FIXTURE = WINDOW / 'operator_harness_v1/fixture-v1'
PARENT = WINDOW / 'operator_source_v1/natural_arithmetic_preview_v1/candidate-v1/sparse'
PINS = {
    'helper': (WINDOW / 'operator_harness_v1/prepare.py', '146d3bb658d719b1bf91d220d9c4a609e4458c591dff990dfdef71e60772c17f'),
    'screen': (WINDOW / 'block_granularity_screen_v1/screen.py', '96ee6ec3f35bd8fa77ed31848660ae27f6bdb5fb9813656a658d1175bd8a0a5a'),
    'source': (WINDOW / 'operator_source_v1/derive.py', '3944bf25a4493a3580e45b3803bd672553b233366897c99f5ceed0a49ac84e85')}
MANIFEST = 'c42a4aabb141ab81247bdc568d766f5694e326624c22f73de4c6623a91dddd14'
INIT = 'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'
SOURCE = 'a79d5b76cf7522c59eb7943e49d2c600e97a00a7a06aa4fdf87c8af85d222ba0'


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def save(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)


def jsonsave(path, value):
    save(path, (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode())


def load(name):
    path, sha = PINS[name]
    raw = path.read_bytes(); need(ident(raw)['sha256'] == sha, 'Pinned ' + name)
    spec = importlib.util.spec_from_file_location('block3_' + name, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def transform(old, helper, screen):
    z = {k: v.copy() for k, v in old.items()}
    local = screen.expand_blocks(helper.decoded_masks(old['local_masks']), 3)
    far = screen.expand_blocks(helper.decoded_masks(old['farther_masks']), 3)
    need(np.array_equal(far, screen.reconstruct_far(local)), 'Fresh cumulative routing reconstruction')
    need(screen.check_edges(local, far) == 24000, 'All reciprocal directed demands')
    prefix = np.concatenate((np.zeros((1000, 1), dtype='<u4'),
        np.cumsum(local.sum(axis=2), axis=1, dtype='<u4')), axis=1)
    z.update(local_masks=screen.pack(local), farther_masks=screen.pack(far),
        local_rank_prefix=prefix.astype(old['local_rank_prefix'].dtype),
        outgoing_counts=far.sum(axis=2).astype(old['outgoing_counts'].dtype),
        compact_slots=prefix[:, -1].astype('<u4'))
    incoming = (local | far[:, :25]).sum(axis=2)
    z['incoming_counts'] = np.stack([np.delete(incoming[o], o//40) for o in range(1000)]).astype(old['incoming_counts'].dtype)
    compact = np.full((1000, int(prefix[:, -1].max())), 65535, dtype='<u2')
    columns = np.zeros_like(old['csr_columns_compact'])
    programs, offsets, bases = [], [], [0]
    for owner in range(1000):
        gids = np.flatnonzero(local[owner].reshape(-1))
        compact[owner, :len(gids)] = gids
        n = int(old['csr_rowptr'][owner, -1])
        cols = old['csr_columns_global'][owner, :n]
        positions = np.searchsorted(gids, cols)
        need(np.array_equal(gids[positions], cols), 'Every original CSR column preserved')
        columns[owner, :n] = positions
        groups = helper.group_maps(z['local_masks'][owner], z['farther_masks'][owner], prefix[owner], owner)
        runs = [helper.encode_group(g) for g in groups]
        program = np.asarray([r for g in runs for r in g], dtype='<u2').reshape(-1, 3)
        need(len(program) <= 203, 'Unchanged descriptor allocation')
        programs.append(program); bases.append(bases[-1] + len(program))
        offsets.append(np.r_[0, np.cumsum([len(g) for g in runs])].astype('<u2'))
    z.update(compact_global_columns=compact, csr_columns_compact=columns,
        descriptors=np.concatenate(programs), descriptor_offsets=np.stack(offsets),
        owner_descriptor_base=np.asarray(bases, dtype='<u4'))
    for key in ('csr_values', 'csr_columns_global', 'csr_rowptr', 'permutation_new_to_old', 'permutation_old_to_new'):
        need(z[key].tobytes() == old[key].tobytes(), 'Immutable matrix/ownership ' + key)
    need(len(z['descriptors']) == 96109 and int(np.diff(bases).max()) == 139, 'Screen descriptor agreement')
    need(int(z['compact_slots'].sum()) == 642930 and int(z['compact_slots'].max()) == 819, 'Screen compact agreement')
    need(117000 + int(z['outgoing_counts'].sum()) + int(np.count_nonzero(z['outgoing_counts'])) == 1349690, 'Screen link census agreement')
    return z


def main(output):
    output = Path(output).resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh direct output')
    helper, screen, source = (load(k) for k in ('helper', 'screen', 'source'))
    raw = (FIXTURE / 'manifest.json').read_bytes(); need(ident(raw)['sha256'] == MANIFEST, 'Parent fixture')
    fm = json.loads(raw)
    raw = (FIXTURE / 'initialization.npz').read_bytes(); need(ident(raw)['sha256'] == INIT, 'Parent initialization')
    with np.load(io.BytesIO(raw), allow_pickle=False) as data:
        old = {k: data[k].copy() for k in data.files}
    raw = (PARENT / 'manifest.json').read_bytes(); need(ident(raw)['sha256'] == SOURCE, 'Parent source manifest')
    sm = json.loads(raw)
    parent_files = {}
    for name, pin in sm['sources'].items():
        value = (PARENT / 'source' / name).read_bytes()
        need(ident(value) == pin, 'Parent source ' + name); parent_files[name] = value
    z = transform(old, helper, screen)
    output.mkdir()
    fixture = output / 'fixture'; fixture.mkdir()
    for name in ('inputs.npz', 'oracle-LOCAL-ONLY.npz'):
        raw = (FIXTURE / name).read_bytes(); need(ident(raw) == fm['artifacts'][name], 'Unchanged ' + name)
        save(fixture / name, raw)
    buf = io.BytesIO(); np.savez_compressed(buf, **z); raw = buf.getvalue()
    save(fixture / 'initialization.npz', raw)
    fm = copy.deepcopy(fm)
    fm.update(schema='block3-transfer-3000-two-H-fixture-v1', parent_fixture_sha256=MANIFEST,
        transfer_granularity_words=3, allocated_descriptor_triples=203, descriptors_max=139,
        descriptor_capacity_deliberately_unchanged=True, source_generator=ident(Path(__file__).read_bytes()),
        status='PASS_HOST_BLOCK3_FIXTURE_ONLY', native_execution=False, compiled_fit=False)
    fm['artifacts']['initialization.npz'] = ident(raw)
    fm['arrays'] = {k: dict(dtype=v.dtype.str, shape=list(v.shape), **ident(v.tobytes())) for k, v in z.items()}
    jsonsave(fixture / 'manifest.json', fm)
    target = output / 'sparse'; directory = target / 'source'
    initializers = []
    for name, raw in parent_files.items():
        if not name.startswith('matrix/'):
            save(directory / name, raw)
    for owner in range(1000):
        y, x = divmod(owner, 40)
        lo, hi = map(int, z['owner_descriptor_base'][owner:owner+2])
        words = np.zeros((203, 3), dtype='<u2'); words[:hi-lo] = z['descriptors'][lo:hi]
        arrays = dict(csr_values=z['csr_values'][owner], csr_columns=z['csr_columns_compact'][owner],
            csr_rowptr=z['csr_rowptr'][owner], owner_tag=np.asarray([owner], dtype='<u4'),
            local_masks=z['local_masks'][owner], farther_masks=z['farther_masks'][owner],
            rank_prefix=z['local_rank_prefix'][owner], incoming_counts=z['incoming_counts'][owner],
            outgoing_counts=z['outgoing_counts'][owner], descriptor_words=words,
            descriptor_offsets=z['descriptor_offsets'][owner])
        text = 'const COMPACT: u16 = %d;\n' % int(z['compact_slots'][owner])
        for name, value in arrays.items():
            typ, extent = sm['exports'][name]
            value = np.asarray(value, dtype={'u16': '<u2', 'u32': '<u4', 'f32': '<f4'}[typ]).reshape(-1)
            need(len(value) == extent, 'Same export extent ' + name)
            native = 'local_rank_prefix' if name == 'rank_prefix' else name
            text += source.native_array(native, value, typ)
            initializers.append(dict(owner=owner, x=x, y=y, symbol=name, initializer_name=native,
                shape=list(value.shape), dtype=str(value.dtype), **ident(value.tobytes())))
        save(directory / ('matrix/pe_%04d.csl' % owner), text.encode())
    sm = copy.deepcopy(sm)
    sm.update(parent_source_manifest_sha256=SOURCE, fixture=fm['artifacts']['initialization.npz'],
        initializers=initializers, transfer_granularity_words=3, descriptor_allocation=203,
        source_only=True, native_qualified=False, actual_kernel_byte_identical_to_word_control=True)
    sm['sources'] = {p.relative_to(directory).as_posix(): ident(p.read_bytes()) for p in sorted(directory.rglob('*')) if p.is_file()}
    need(len(sm['sources']) == 1004, 'Closed source inventory')
    need(sm['sources']['kernel.csl'] == ident(parent_files['kernel.csl']), 'Identical kernel bytes')
    jsonsave(target / 'manifest.json', sm)
    delta = 4*z['compact_slots'].astype('i8') + 4*((z['compact_slots'].astype('i8')+31)//32)
    prior = old['compact_slots'].astype('i8'); delta -= 4*prior + 4*((prior+31)//32)
    result = dict(status='PASS_BLOCK3_SOURCE_PREPARED_UNCOMPILED', transfer_granularity_words=3,
        fixture_manifest=ident((fixture/'manifest.json').read_bytes()),
        source_manifest=ident((target/'manifest.json').read_bytes()),
        initializer=fm['artifacts']['initialization.npz'], kernel_unchanged=True,
        unchanged_inputs_and_local_oracle=True, all_CSR_references_preserved=1259670,
        descriptor_allocation=203, actual_descriptor_max=139, total_link_words_per_H=1349690,
        same_owner_declared_buffer_delta_max_bytes=int(delta.max()),
        compiled_fit=False, launch_admitted=False, native_speedup=False)
    jsonsave(output/'result.json', result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--output', type=Path, required=True)
    main(p.parse_args().output)
