"""Freeze a tiny reduction-only fixture; no SDK, matrix product or solver."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import time
import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / 'continuation_research_20260910/native192_compensated_v1/host/evidence-v1'
MANIFEST_SHA = '09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47'
ARRAYS_SHA = '9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18'
ORDER = (7, 0, 1, 2, 3, 4, 5, 6)
SEQUENCE = [(0,'checkpoint_like'),(1,'checkpoint_like'),(2,'checkpoint_like'),
            (1,'association_probe'),(2,'association_probe'),(1,'zero'),(2,'zero'),
            (1,'checkpoint_like'),(2,'checkpoint_like'),(0,'checkpoint_like')]

def require(value, message):
    if not bool(value): raise ValueError(message)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def fp(value):
    return struct.unpack('<f', struct.pack('<f', float(value)))[0]

def word(value):
    return struct.unpack('<I', struct.pack('<f', float(value)))[0]

def sum3(values):
    result = 0.0
    for value in values: result = fp(result + float(value))
    return result

def replay(bits):
    a = np.asarray(bits, dtype='u4').view('f4')
    out = []
    for lane in range(3):
        rows = []
        for y in range(8):
            accum = float(a[y,7,lane])
            for x in ORDER[1:]: accum = fp(accum + float(a[y,x,lane]))
            rows.append(accum)
        accum = rows[7]
        for y in ORDER[1:]: accum = fp(accum + rows[y])
        out.append(word(accum))
    return np.array(out, dtype='u4')

def construct(qbits):
    require(qbits.shape == (192,) and qbits.dtype == np.dtype('u4'), 'Charge source ABI')
    q = qbits.view('f4')
    a = np.empty((8,8,3), dtype='f4')
    residual = np.array([fp(((i % 17)-8) * 2**-12) for i in range(192)], dtype='f4')
    for y in range(8):
        for x in range(8):
            i = 24*y + 3*x
            a[y,x] = [sum3([fp(float(v)*float(v)) for v in residual[i:i+3]]),
                      sum3(q[i:i+3]), sum3(abs(float(v)) for v in q[i:i+3])]
    # Positive lanes and cancellation lane; fixed exponents, no subnormals.
    b = np.empty((8,8,3), dtype='f4')
    for y in range(8):
        for x in range(8):
            b[y,x,0] = fp(2**24 if x == 7 else (x+1) * 0.5)
            b[y,x,1] = fp((2**24 if x == 7 else -2**24 if x == 0 else (x+y+1)*0.25) * (-1 if y%2 else 1))
            b[y,x,2] = fp(abs(float(b[y,x,1])) + (y+1)*0.25)
    arrays = dict(source_charge_bits=qbits.copy(), synthetic_residual_bits=residual.view('u4').copy(),
                  input_checkpoint_like=a.view('u4').copy(), input_association_probe=b.view('u4').copy(),
                  input_zero=np.zeros((8,8,3), dtype='u4'))
    for case in ('checkpoint_like','association_probe','zero'):
        v = arrays['input_'+case]
        require(np.isfinite(v.view('f4')).all(), 'Finite fixture')
        require(not np.any(((v&0x7f800000)==0)&((v&0x7fffff)!=0)), 'No subnormal fixture')
        arrays['expected_'+case] = replay(v)
    # Ensure the probe actually distinguishes at least one alternative association.
    alternative = np.zeros(3, dtype='f4')
    for row in b.reshape(64,3): alternative = np.asarray(alternative + row, dtype='f4')
    require(not np.array_equal(alternative.view('u4'), arrays['expected_association_probe']), 'Association-sensitive fixture')
    return arrays

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); started=time.monotonic()
    require(sha(SOURCE/'manifest.json') == MANIFEST_SHA and sha(SOURCE/'arrays.npz') == ARRAYS_SHA, 'Pinned old fixture')
    old = json.loads((SOURCE/'manifest.json').read_bytes())
    with np.load(SOURCE/'arrays.npz',allow_pickle=False) as z:
        require(z['global_rhs_bits'].shape==(192,3), 'Source RHS shape')
        qbits=z['global_rhs_bits'][:,2].copy()
    arrays=construct(qbits)
    args.output.mkdir(exist_ok=False)
    with (args.output/'arrays.npz').open('xb') as f: np.savez_compressed(f,**arrays)
    manifest=dict(schema=1,status='PASS_OFFLINE_REDUCTION_FIXTURE',primitive_only=True,
        geometry=old['geometry'],capacities=old['capacities'],
        source_pins=dict(manifest=MANIFEST_SHA,arrays=ARRAYS_SHA),source_charge_provenance=old['charge_input'],
        source_slice_scope='Preserved first192 charges as arithmetic inputs; not a 192-atom chemical system',
        residual_scope='Synthetic residual-like values ((i%17)-8)*2^-12; not a measured projected residual',
        reduction_order=dict(row=list(ORDER),column=list(ORDER),rounding='FP32 after every separate add; no initial +0'),
        call_sequence=[dict(epoch=i+1,mode=mode,case=case) for i,(mode,case) in enumerate(SEQUENCE)],
        entrypoint_calls=10,scalar_mode_calls=4,packed_mode_calls=4,wrapper_mode_calls=2,output_scalars=1536,
        arrays_bytes=(args.output/'arrays.npz').stat().st_size, arrays_sha256=sha(args.output/'arrays.npz'),
        arrays={k:dict(shape=list(v.shape),dtype=v.dtype.str,raw_bytes=v.nbytes) for k,v in arrays.items()},
        builder_sha256=sha(__file__),solver_runs=0,SDK_calls=0,wall_seconds=time.monotonic()-started)
    require(manifest['wall_seconds']<10,'Fixture construction bound')
    with (args.output/'manifest.json').open('x') as f: json.dump(manifest,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=manifest['status'],arrays_sha256=manifest['arrays_sha256'],wall_seconds=manifest['wall_seconds'])))

if __name__=='__main__': main()
