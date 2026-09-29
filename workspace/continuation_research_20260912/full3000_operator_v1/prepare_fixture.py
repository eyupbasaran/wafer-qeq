"""Prepare input-only full3000 operator data with exact coordinate round trips.

No H product, linear solve, SDK import, compiler or network. Reuses the pinned
SDK preprocess adapter; references and expected outputs are never packaged.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INPUT = ROOT / 'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only'
PINS = {
    'manifest.json': (380, '8a329fb656488e60bde7434143c3ab0021e81db9f12610b58467d303e21dee65'),
    'h32_csr.npz': (5605107, '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
    'solver-inputs.npz': (744, '6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'),
}


def identity(path):
    raw = path.read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def vectors(chi):
    if chi.shape != (3000,) or chi.dtype != np.dtype('f4') or not np.isfinite(chi).all():
        raise ValueError('Finite FP32 chi[3000] required')
    index = np.arange(3000, dtype=np.int32)
    # Every probe value has a distinct signed magnitude and is exactly dyadic.
    # It is an operator test input, not a proposed physical charge vector.
    probe = ((2 * index + 1) * np.where(index % 2 == 0, 1, -1)).astype('f4') / np.float32(4096)
    return np.stack((chi, probe), axis=1).astype('f4')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(exist_ok=False)
    result = dict(status='FAIL_INPUT_PREPARATION', H_products=0, solves=0)
    start = time.monotonic()
    try:
        inputs = {name: identity(INPUT / name) for name in PINS}
        for name, (size, digest) in PINS.items():
            if inputs[name] != dict(bytes=size, sha256=digest):
                raise ValueError('Frozen input identity: ' + name)
        meta = json.loads((INPUT / 'manifest.json').read_text())
        if (meta['n'], meta['nnz'], meta['case_id']) != (3000, 1259670, 'R1_997'):
            raise ValueError('Frozen case mismatch')
        helper = ROOT / 'overnight_research_20260910/sdk_baseline_v1/host/native_bundle.py'
        spec = importlib.util.spec_from_file_location('preserved_native_bundle', helper)
        bundle = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bundle)
        upstream, adapter = bundle.load_helpers()
        h = sparse.load_npz(INPUT / 'h32_csr.npz')
        with np.load(INPUT / 'solver-inputs.npz', allow_pickle=False) as z:
            if set(z.files) != {'chi', 'B', 'w'}:
                raise ValueError('Exact solver input inventory')
            rhs = vectors(z['chi'].copy())
        info, _, report = bundle.pack_matrix(h, 40, 25, upstream, adapter)
        caps = {name: int(info[name]) for name in ('max_local_nnz', 'max_local_nnz_cols', 'max_local_nnz_rows')}
        if list(caps.values()) != [2165, 75, 120]:
            raise ValueError('Exact current-frame capacities')
        # Only matrix and source vectors enter this archive. Ownership outputs
        # and the independent numerical oracle stay outside the remote inputs.
        arrays = {'input_' + name: info[name].copy() for name in bundle.MATRIX_NAMES}
        arrays['global_rhs_bits'] = rhs.view('u4').copy()
        if time.monotonic() - start > 120:
            raise ValueError('Input preparation exceeded intended time bound')
        if inputs != {name: identity(INPUT / name) for name in PINS}:
            raise ValueError('Frozen input changed while packing')
        with (args.output / 'arrays.npz').open('xb') as f:
            np.savez_compressed(f, **arrays)
        result.update(status='PASS_INPUT_ONLY_COORDINATE_AND_WIRE_ROUNDTRIP',
                      schema='full3000-shared-operator-input-v1', source_inputs=inputs,
                      producer=identity(Path(__file__)), packing_helper=identity(helper),
                      n=3000, nnz=1259670, width=40, height=25, capacities=caps,
                      input_labels=['chi', 'probe'],
                      call_sequence=[dict(epoch=1, mode=0, vector='chi'), dict(epoch=2, mode=1, vector='probe'),
                                     dict(epoch=3, mode=1, vector='chi'), dict(epoch=4, mode=0, vector='probe')],
                      probe_definition='((-1)^i)*(2*i+1)/4096, i=0..2999; operator test input only',
                      array_archive=identity(args.output / 'arrays.npz'),
                      arrays={name: dict(shape=list(v.shape), dtype=v.dtype.str, raw_bytes=v.nbytes)
                              for name, v in arrays.items()},
                      roundtrip_report=report,
                      wall_seconds=time.monotonic()-start,
                      numerical_outputs_generated=False)
    except BaseException as exc:
        result['error'] = repr(exc)
    with (args.output / 'manifest.json').open('x') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in result.items() if k not in ('arrays', 'roundtrip_report', 'source_inputs')}, indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__':
    raise SystemExit(main())
