"""Pure local interval decoding; no device/custody or numerical qualification."""
import numpy as np
NAMES=('matrix_input_validation','precheck_ready_wait','zero_fill_owned_insert','gather_wait',
       'replica_echo_validation','naive_row_arithmetic','done_collective_wait')
MOD=2**48


def decode(wire):
    if wire.dtype!=np.dtype('u4') or wire.shape!=(25000,):
        raise ValueError('One widened u16 COL_MAJOR rectangle')
    # Match the qualified MEMCPY_16BIT ABI; upper halves are not scientific data.
    # The runtime must preserve the complete original uint32 wire separately.
    return (wire.reshape((25,40,25),order='F')&np.uint32(65535)).astype('u2')


def intervals(words):
    if words.dtype!=np.dtype('u2') or words.shape!=(25,40,25):raise ValueError('Full1000PE profile ABI')
    if not np.all(words[:,:,24]==255):raise ValueError('All eight markers required on all PEs')
    clock=words[:,:,:24].astype('u8').reshape(25,40,8,3)
    ticks=clock[:,:,:,0]+(clock[:,:,:,1]<<16)+(clock[:,:,:,2]<<32)
    delta=(ticks[:,:,1:]-ticks[:,:,:-1])&np.uint64(MOD-1)
    if np.any(delta>=MOD//2):raise ValueError('Reversed or implausibly separated same-PE clocks')
    total=(ticks[:,:,-1]-ticks[:,:,0])&np.uint64(MOD-1)
    if not np.array_equal(delta.sum(axis=2),total):raise ValueError('Exact local telescoping closure')
    return dict(local_durations=delta,local_total=total,
        phases={name:dict(min=int(delta[:,:,i].min()),median=float(np.median(delta[:,:,i])),
            max=int(delta[:,:,i].max())) for i,name in enumerate(NAMES)},
        cross_PE_absolute_alignment_assumed=False,phase_maxima_summed=False,qualification=False)
