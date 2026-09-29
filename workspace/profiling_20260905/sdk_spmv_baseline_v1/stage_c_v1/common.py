"""Pinned package/input custody and exclusive raw storage for Stage C."""
from __future__ import annotations
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys

PREPARATION_SHA = 'b85c42855ae6aafa0d0de2a58df31dd8e624581f43b7d0d6b6a21a1ee06b2c1c'
SDK_IMAGE_SHA = '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
PARAMS = {'nrows':105,'ncols':105,'pcols':15,'prows':7,'max_local_nnz':105,
          'max_local_nnz_cols':7,'max_local_nnz_rows':15,'local_vec_sz':1,
          'local_out_vec_sz':1,'y_pad_start_row_idx':15}
RUNTIME_ADDITIONS = {'generated/MEMCPY_XY_ROUTES.elf','generated/coord.elf','generated/default.elf'}


def require(condition, message):
    if not condition: raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024), b''): h.update(block)
    return h.hexdigest()


def relative(name):
    p = PurePosixPath(name)
    require(not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name
            and p.as_posix() == name and p.parts, 'Unsafe relative path')
    return p


def write_json(path, value):
    data = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    with Path(path).open('xb') as stream:
        stream.write(data); stream.flush(); os.fsync(stream.fileno())


def inventory(root):
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), 'Bad inventory root')
    result = {}
    for path in sorted(root.rglob('*')):
        require(not path.is_symlink(), 'Symlink in inventory')
        if path.is_file(): result[path.relative_to(root).as_posix()] = {'bytes':path.stat().st_size,'sha256':sha(path)}
    return result


def verify_records(root, records):
    for name, record in records.items():
        path = Path(root).joinpath(*relative(name).parts)
        require(path.is_file() and not path.is_symlink(), 'Missing source: ' + name)
        require(path.stat().st_size == record['bytes'] and sha(path) == record['sha256'], 'Source hash differs: ' + name)


def verify_package(root, expected_sha=None):
    root = Path(root)
    manifest_path = root / 'package_manifest.json'
    if expected_sha: require(sha(manifest_path) == expected_sha, 'Package manifest hash differs')
    manifest = json.loads(manifest_path.read_text())
    require(manifest['schema'] == 'qeq-sdk-native-stage-c-package-v1'
            and manifest['scope']['scalar_calls'] == 8 and manifest['scope']['builds'] == 1
            and manifest['scope']['physical_endpoint'] is None, 'Wrong campaign scope')
    verify_records(root, manifest['files'])
    parent = root / 'preparation'
    require(sha(parent / 'preparation.json') == PREPARATION_SHA, 'Stage-B identity differs')
    verify_records(parent, json.loads((parent/'preparation.json').read_text())['files'])
    return manifest


def load_numerical_inputs(root):
    root = Path(root)
    sys.path.insert(0, str(root / 'preparation/sources'))
    from inputs import load_inputs
    from numerics import build_oracle
    bundle = load_inputs(root / 'stage_a')
    oracles = {name:build_oracle(bundle['h'], value['p'], value['mask']) for name,value in bundle['cases'].items()}
    frozen = json.loads((root/'preparation/numerical-oracles.json').read_text())
    require({name:o.report() for name,o in oracles.items()} == frozen, 'Frozen numerical policy differs')
    return bundle, oracles


class CaptureStore:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(exist_ok=False)
        self.records = []

    def save(self, label, arrays):
        import numpy as np
        require(re.fullmatch(r'[a-z0-9-]{1,80}', label) is not None, 'Invalid capture label')
        require(isinstance(arrays, dict) and arrays, 'Empty raw record')
        require(all(isinstance(x,np.ndarray) and not x.dtype.hasobject for x in arrays.values()), 'Bad raw dtype')
        stream = io.BytesIO(); np.savez_compressed(stream, **arrays)
        data = stream.getvalue(); path = self.root / (label + '.npz')
        with path.open('xb') as out: out.write(data); out.flush(); os.fsync(out.fileno())
        require(path.read_bytes() == data, 'Raw write verification failed')
        record = {'label':label,'file':path.name,'bytes':len(data),'sha256':sha(path),
                  'arrays':{name:{'shape':list(x.shape),'dtype':str(x.dtype)} for name,x in arrays.items()}}
        write_json(self.root / (label + '.json'), record)
        self.records.append(record)


class RecordingBackend:
    """Preserve each completed transfer even if a later group transfer fails."""
    def __init__(self, backend, store):
        self.backend, self.store = backend, store
        self.operations, self.counter = [], 0

    def _call(self, kind, name, function, *args):
        event = {'operation':kind,'name':name,'status':'started'}
        self.operations.append(event)
        try:
            result = function(name,*args)
            if kind == 'download':
                label = f'transfer-{self.counter:03d}'
                self.store.save(label, {'raw_words':result.copy()})
                event['capture'] = label; self.counter += 1
            event['status'] = 'completed'
            return result
        except BaseException as error:
            event.update(status='failed',error=repr(error)); raise

    def upload(self,name,wire): return self._call('upload',name,self.backend.upload,wire.copy())
    def download(self,name,template): return self._call('download',name,self.backend.download,template.copy())
    def launch(self,name): return self._call('launch',name,self.backend.launch)
