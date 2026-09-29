"""Independent source-prescribed allreduce association and epoch bit checks.

Array ABI is [y,x,lane], uint32 bits. Only fixed 8x8, three-lane SUM is in scope.
The source executes row then column reductions on every PE, then broadcasts the
bottom-right result; unused column reductions are represented in the ledger.
"""
import numpy as np
from binary32 import checked, fold_seeded

SOURCE_PE_SHA256 = '9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3'
SOURCE_LAYOUT_SHA256 = 'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'
ORDER = (7, 0, 1, 2, 3, 4, 5, 6)
POISON = 0xdeadbeef
U32_EXTENTS = dict(run_config=2, input_bits=3, output_bits=3, input_echo_bits=3,
                  lane_status=12, body_status=8, wrapper_status=12,
                  time_words=6, cumulative_errors=1, arithmetic_status=12,
                  directional_history=120, owner_arrivals=48, owner_final_state=6)
F32_EXTENTS = dict(precheck_result=3, ready_result=3, done_result=3)


def require(ok, message):
    if not bool(ok):
        raise ValueError(message)


def strict_array(value, dtype, shape, name):
    require(isinstance(value, np.ndarray) and value.dtype == np.dtype(dtype) and value.shape == shape,
            'Exact dtype/shape: '+name)
    return value


def native_sum_bits(inputs):
    strict_array(inputs, 'uint32', (8,8,3), 'inputs')
    original = inputs.tolist()
    for row in original:
        for pe in row:
            for lane in pe:
                checked(lane)
    row_state = [[list(pe) for pe in row] for row in original]
    for y in range(8):
        for lane in range(3):
            row_state[y][7][lane] = fold_seeded([original[y][x][lane] for x in ORDER])
    column_state = [[list(pe) for pe in row] for row in row_state]
    for x in range(8):
        for lane in range(3):
            column_state[7][x][lane] = fold_seeded([row_state[y][x][lane] for y in ORDER])
    return dict(result_bits=np.asarray(column_state[7][7], dtype=np.uint32),
                row_east_bits=np.asarray([row_state[y][7] for y in range(8)], dtype=np.uint32),
                column_south_bits=np.asarray(column_state[7], dtype=np.uint32),
                all_pe_additions=336, final_root_dependency_additions=189,
                maximum_contribution_add_depth=14, normal_or_zero=True,
                row_order=list(ORDER), column_order=list(ORDER))


def expected_status(epoch, mode):
    require(type(epoch) is int and 1 <= epoch <= 65535, 'Epoch range')
    require(type(mode) is int and mode in (0,1,2), 'Mode range')
    work = int(mode != 0)
    calls = 3 if mode == 1 else 1 if mode == 2 else 0
    return np.asarray([1,mode,calls,calls,3*work,1,0,1], dtype=np.uint32)


def audit_epoch(inputs, raw, epoch, mode):
    require(set(raw) == set(U32_EXTENTS)|set(F32_EXTENTS), 'Exact epoch observation fields')
    strict_array(inputs, 'uint32', (8,8,3), 'inputs')
    expected = native_sum_bits(inputs)['result_bits'] if mode else np.full(3,POISON,dtype=np.uint32)
    expected_body = expected_status(epoch, mode)
    for name, extent in U32_EXTENTS.items():
        strict_array(raw[name], 'uint32', (8,8,extent), name)
    for name, extent in F32_EXTENTS.items():
        strict_array(raw[name], 'float32', (8,8,extent), name)
        require(np.isfinite(raw[name]).all(), 'Finite protocol receipt')
    require(np.array_equal(raw['input_bits'], inputs), 'Resident inputs changed')
    require(np.array_equal(raw['input_echo_bits'], inputs), 'Input echo mismatch')
    reset_status=np.zeros((8,8,12),dtype=np.uint32)
    reset_status[:,:,1]=1
    require(np.array_equal(raw['arithmetic_status'],reset_status), 'Native diagnostics reset only')
    for name in ('directional_history','owner_arrivals','owner_final_state'):
        require(np.all(raw[name]==POISON), 'No native diagnostic activity: '+name)
    root_clock = None
    for y in range(8):
        for x in range(8):
            root = int((x,y) == (7,7))
            require(np.array_equal(raw['run_config'][y,x], [epoch,mode]), 'Run config')
            require(np.array_equal(raw['output_bits'][y,x], expected), 'Independent SUM or poison bits')
            require(np.array_equal(raw['body_status'][y,x], expected_body), 'Body calls/reset/status')
            lanes = np.asarray([[epoch,mode,int(mode != 0),int(v)] for v in expected], dtype=np.uint32).reshape(12)
            require(np.array_equal(raw['lane_status'][y,x], lanes), 'Lane completion/epoch/bits')
            wrapper = [1,epoch,2,0,root,root,1,1,1,mode,epoch,epoch]
            require(np.array_equal(raw['wrapper_status'][y,x], wrapper), 'Wrapper completion')
            require(raw['cumulative_errors'][y,x,0] == 0, 'Sticky errors')
            for name, value in [('precheck_result',[epoch,mode,0]),
                                ('ready_result',[64,64*epoch,0]),('done_result',[64,64*epoch,0])]:
                require(np.array_equal(raw[name][y,x].view(np.uint32), np.asarray(value,dtype=np.float32).view(np.uint32)),
                        'Exact protocol receipt: '+name)
            words = raw['time_words'][y,x].tolist()
            require(all(v <= 65535 for v in words), 'Timestamp lane exceeds16bits')
            if root:
                start = words[0] | words[1]<<16 | words[2]<<32
                end = words[3] | words[4]<<16 | words[5]<<32
                require(0 < start < end < (1<<48), 'Nonwrapping positive root interval')
                root_clock = dict(start=start,end=end,cycles=end-start)
            else:
                require(words == [0]*6, 'Nonroot clock must remain zero')
    return dict(epoch=epoch,mode=mode,output_bits=expected.tolist(),root_clock=root_clock,
                checked_output_words=192,checked_PE_count=64,
                source_SUM_calls=3 if mode==1 else 1 if mode==2 else 0)


def audit_repeats(records):
    """records are (input_bits, raw, epoch, mode), with caller-authenticated order."""
    require(len(records)==10, 'Fixed ten epochs')
    modes = [0,1,2,1,2,1,2,1,2,0]
    results = []
    observed = {}
    for index, (inputs,raw,epoch,mode) in enumerate(records):
        require(epoch==index+1 and mode==modes[index], 'Fixed epoch/mode order')
        results.append(audit_epoch(inputs,raw,epoch,mode))
        if mode:
            key = inputs.tobytes()
            if key in observed:
                require(np.array_equal(observed[key],raw['output_bits']), 'Packed/scalar/repeat output mismatch')
            else:
                observed[key] = raw['output_bits'].copy()
    return results
