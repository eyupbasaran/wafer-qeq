"""Tiny FP32/order/ownership models only, never SDK or a scientific solver."""
import hashlib
from pathlib import Path
import types
import numpy as np

HERE = Path(__file__).resolve().parent
PARENT_MODEL = HERE.parents[1] / 'exact_gather_source_v1/model.py'
PARENT_MODEL_SHA = '7a9b0d68d58c84e4864b273e1f2ed2c5094fd21276c55e62a3010d5416dfed77'
POISON = np.uint32(0xdeadbeef)


def regular(x):
    x = np.asarray(x)
    if x.dtype != np.dtype('f4'):
        raise ValueError('Explicit FP32')
    mag = x.view('u4') & np.uint32(0x7fffffff)
    if not np.all((mag == 0) | ((mag >= 0x00800000) & (mag < 0x7f800000))):
        raise ValueError('Normal finite or zero only')
    return x


def add(a, b):
    return regular(np.add(a, b, dtype='f4'))[()]


def mul(a, b):
    return regular(np.multiply(a, b, dtype='f4'))[()]


def sub(a, b):
    flipped = np.asarray(b, dtype='f4').view('u4') ^ np.uint32(0x80000000)
    return add(a, flipped.view('f4'))


def lanes(mask):
    if mask not in (1, 2, 3):
        raise ValueError('Active mask must be 1, 2 or 3')
    return (0, 1) if mask == 3 else (mask - 1,)


def pack_owner_bits(bits, mask):
    bits = np.asarray(bits)
    if bits.shape != (35, 2, 3) or bits.dtype != np.dtype('u4'):
        raise ValueError('Two fixed owner-lane slots')
    active = lanes(mask)
    selected = bits[:, active, :].transpose(0, 2, 1).copy()
    regular(selected.view('f4'))
    selected[(selected & np.uint32(0x7fffffff)) == 0] = 0
    return selected.reshape(35, 3 * len(active))


def paired_csr(values, columns, rowptr, vectors, mask, mode):
    values = regular(values)
    vectors = np.asarray(vectors)
    columns, rowptr = np.asarray(columns), np.asarray(rowptr)
    active = lanes(mask)
    if mode not in (0, 1) or vectors.dtype != np.dtype('f4') or vectors.ndim != 2 or vectors.shape[1] != 2:
        raise ValueError('Arithmetic mode and two vector slots')
    regular(vectors[:, active])
    if rowptr.shape != (4,) or rowptr[0] != 0 or rowptr[-1] != len(values) or columns.shape != values.shape:
        raise ValueError('Three complete CSR rows')
    if np.any(np.diff(rowptr) < 0) or np.any(columns < 0) or np.any(columns >= len(vectors)):
        raise ValueError('CSR bounds')
    output = np.full((2, 3), POISON, dtype='u4')
    count = 0
    for row in range(3):
        start, end = map(int, rowptr[row:row+2])
        if np.any(np.diff(columns[start:end]) <= 0):
            raise ValueError('Strict column order')
        sums = np.zeros(2, dtype='f4')
        corrections = np.zeros(2, dtype='f4')
        for k in range(start, end):
            coefficient, column = values[k], int(columns[k])
            for packed, source in enumerate(active):
                product = mul(coefficient, vectors[column, source])
                old = sums[packed]
                updated = add(old, product)
                if mode == 1:
                    delta = add(sub(old, updated), product) if abs(old) >= abs(product) else add(sub(product, updated), old)
                    corrections[packed] = add(corrections[packed], delta)
                sums[packed] = updated
                count += 1
        for packed, source in enumerate(active):
            answer = add(sums[packed], corrections[packed]) if mode == 1 else sums[packed]
            output[source, row] = np.asarray(answer).view('u4')
    return output, count


def separate_lane(values, columns, rowptr, vector, mode):
    """Independent scalar order reference: no packed lane loop or shared state."""
    out = np.zeros(3, dtype='f4')
    for row in range(3):
        s = np.float32(0); c = np.float32(0)
        for k in range(int(rowptr[row]), int(rowptr[row+1])):
            x = mul(values[k], vector[int(columns[k])]); t = add(s, x)
            if mode:
                residual = add(sub(s, t), x) if abs(s) >= abs(x) else add(sub(x, t), s)
                c = add(c, residual)
            s = t
        out[row] = add(s, c) if mode else s
    return out.view('u4')


def reduce_words(words):
    words = regular(words)
    if words.shape != (35, 4):
        raise ValueError('Four words from all35 owners')
    grid = words.reshape(5, 7, 4)
    rows = grid[:, 6].copy()
    for x in range(6):
        rows = add(rows, grid[:, x])
    answer = rows[4].copy()
    for y in range(4):
        answer = add(answer, rows[y])
    return answer


def guarded_sum(values, errors=None):
    values = regular(values)
    if values.shape != (35, 2):
        raise ValueError('Two local scalar values per owner')
    if errors is None:
        errors = np.zeros(35, dtype='f4')
    errors = regular(errors)
    if errors.shape != (35,) or np.any((errors != 0) & (errors != 1)):
        raise ValueError('One local error indicator')
    result = reduce_words(np.column_stack((values, np.ones(35, dtype='f4'), errors)))
    if result[2] != np.float32(35) or result[3] != np.float32(0):
        raise ValueError('Collective census/error rejected')
    return result


def load_transfer_model():
    """Only generalize the frozen model's local extent3; queue/retirement stay unchanged."""
    raw = PARENT_MODEL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT_MODEL_SHA:
        raise ValueError('Transfer-model pin')
    text = raw.decode().replace('\r\n', '\n')
    edits = [
        ('def request(w,h,owner,axis,k,send,state):', 'def request(w,h,owner,axis,k,send,state,local=3):', 1),
        ('length=3*w', 'length=local*w', 1), ('length=3\n', 'length=local\n', 1),
        ('3*(w*y+x', 'local*(w*y+x', 4),
        ('def __init__(self,w,h,policy):', 'def __init__(self,w,h,policy,local=3):', 1),
        ('self.n=3*self.o;self.policy=policy', 'self.n=local*self.o;self.local=local;self.policy=policy', 1),
        ('source.shape==(self.o,3)', 'source.shape==(self.o,self.local)', 1),
        ('base=3*owner;self.data[owner,base:base+3]=expected[base:base+3]',
         'base=self.local*owner;self.data[owner,base:base+self.local]=expected[base:base+self.local]', 1),
        ('self.tags[owner,base:base+3]=np.arange(base,base+3)',
         'self.tags[owner,base:base+self.local]=np.arange(base,base+self.local)', 1),
        ("'horizontal_messages' if sl==3 else", "'horizontal_messages' if sl==self.local else", 1),
        ('request(self.w,self.h,owner,axis[owner],stage[owner],send,state)',
         'request(self.w,self.h,owner,axis[owner],stage[owner],send,state,self.local)', 1),
    ]
    for old, new, count in edits:
        if text.count(old) != count:
            raise ValueError('Model adaptation exact anchor: ' + old)
        text = text.replace(old, new)
    module = types.ModuleType('paired_transfer_model')
    module.__file__ = str(PARENT_MODEL)
    exec(compile(text, str(PARENT_MODEL), 'exec'), module.__dict__)
    return module


class GatherSession:
    """Repeated width switches using the parent asynchronous rendezvous model."""
    def __init__(self, policy):
        self.engine = load_transfer_model().Simulation(7, 5, policy)
        self.epoch = 0
        self.backing = np.zeros((35, 210), dtype='u4')

    def run(self, bits, mask):
        packed = pack_owner_bits(bits, mask)
        local = packed.shape[1]
        self.engine.local = local
        self.engine.n = 35 * local
        self.engine.data = np.zeros((35, self.engine.n), dtype='u4')
        self.engine.tags = np.full((35, self.engine.n), -1, dtype='i4')
        self.epoch += 1
        report = self.engine.run_epoch(packed, self.epoch)
        self.backing.fill(0)
        self.backing[:, :self.engine.n] = self.engine.data
        return report
