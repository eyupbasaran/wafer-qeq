"""Pure FP32 arithmetic oracle for fixed-capacity complete-row replay."""
import numpy as np

CAPACITY = 512
H2D = dict(row_config=4, coefficient_bits=512, q_bits=512)
D2H = dict(products=(512, 'u4'), tree_nodes=(1023, 'u4'), prefix=(513, 'u4'), status=(12, 'u4'))
GEOMETRY = dict(width=2, height=2, owners=4)


def require(value, message):
    if not bool(value):
        raise ValueError(message)


def validate_input(coefficient_bits, q_bits, active, width):
    require(type(active) is int and type(width) is int and 1 <= active <= CAPACITY, 'Active integer range')
    require(width == 1 << (active-1).bit_length() and width <= CAPACITY, 'Exact per-row tree width')
    for a in (coefficient_bits, q_bits):
        require(a.dtype == np.dtype('u4') and a.shape == (CAPACITY,), 'Input bit ABI')
        require(np.isfinite(a.view('f4')).all(), 'Finite input values')
        require(np.all(a[active:] == 0), 'Positive-zero input padding')


def row_model(coefficient_bits, q_bits, active, width):
    validate_input(coefficient_bits, q_bits, active, width)
    with np.errstate(over='raise', invalid='raise', divide='raise', under='ignore'):
        products = np.multiply(coefficient_bits.view('f4'), q_bits.view('f4'), dtype=np.float32)
        tree = np.zeros(1023, dtype=np.float32)
        tree[:width] = products[:width]
        first, count, target = 0, width, width
        while count > 1:
            tree[target:target+count//2] = np.add(tree[first:first+count:2], tree[first+1:first+count:2], dtype=np.float32)
            first, target, count = target, target+count//2, count//2
        prefix = np.zeros(513, dtype=np.float32)
        for i in range(512):
            prefix[i+1] = np.add(prefix[i], products[i], dtype=np.float32)
    require(all(np.isfinite(a).all() for a in (products, tree, prefix)), 'Finite arithmetic outputs')
    return dict(products=products.view('u4').copy(), tree_nodes=tree.view('u4').copy(), prefix=prefix.view('u4').copy())


def expected_status(owner, row, active, width, epoch):
    require(all(type(v) is int for v in (owner, row, active, width, epoch)), 'Metadata integers')
    require(0 <= owner < 4 and 0 <= row < 3000 and epoch in (1, 2), 'Metadata range')
    return np.asarray([1, epoch, owner, row, active, width, 512, width-1, 512, 2*width-2, 0, epoch], dtype='u4')


def make_arrays(rows, coefficients, gathered_q):
    require(len(rows) == len(coefficients) == len(gathered_q) == 4 and len(set(rows)) == 4, 'Four distinct rows')
    a = dict(input_coefficient_bits=np.zeros((2, 2, 512), dtype='u4'), input_q_bits=np.zeros((2, 2, 512), dtype='u4'))
    for name, (extent, _) in D2H.items():
        if name != 'status':
            a['expected_'+name] = np.zeros((2, 2, extent), dtype='u4')
    for epoch in (1, 2):
        a[f'epoch_{epoch}_row_config'] = np.zeros((2, 2, 4), dtype='u4')
        a[f'expected_epoch_{epoch}_status'] = np.zeros((2, 2, 12), dtype='u4')
    for owner, row in enumerate(rows):
        y, x = divmod(owner, 2)
        c, q = coefficients[owner], gathered_q[owner]
        require(c.dtype == q.dtype == np.float32 and c.ndim == q.ndim == 1 and c.shape == q.shape, 'Active FP32 input vectors')
        n = len(c)
        require(1 <= n <= 512, 'Active capacity')
        width = 1 << (n-1).bit_length()
        a['input_coefficient_bits'][y, x, :n] = c.view('u4')
        a['input_q_bits'][y, x, :n] = q.view('u4')
        expected = row_model(a['input_coefficient_bits'][y, x], a['input_q_bits'][y, x], n, width)
        for name, values in expected.items():
            a['expected_'+name][y, x] = values
        for epoch in (1, 2):
            a[f'epoch_{epoch}_row_config'][y, x] = [epoch, row, n, width]
            a[f'expected_epoch_{epoch}_status'][y, x] = expected_status(owner, row, n, width, epoch)
    return a


def coverage(words):
    require(words.dtype == np.dtype('u4'), 'Coverage bits')
    exponent = words & np.uint32(0x7f800000)
    mantissa = words & np.uint32(0x007fffff)
    return dict(words=int(words.size), finite=int(np.count_nonzero(exponent != 0x7f800000)),
        subnormal=int(np.count_nonzero((exponent == 0) & (mantissa != 0))),
        positive_zero=int(np.count_nonzero(words == 0)), negative_zero=int(np.count_nonzero(words == 0x80000000)))
