"""LOCAL ONLY: raw-wire audit and exact gamma117 numerical acceptance.

This module and oracle must never enter the remote runtime payload. A successful
audit still needs the independent receipt/ACK/fatal/process and source/ELF join.
"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import numpy as np
import contract as c

ORACLE_SHA = '54dcdd815ffb7537ba2c7fbfdc67a2c143f3928c27c4921534787e95f71cc61e'


def load_oracle(fixture, manifest):
    raw = c.read(Path(fixture)/'oracle-LOCAL-ONLY.npz')
    c.need(c.identity(raw) == manifest['local_oracle_archive'] and c.identity(raw)['sha256'] == ORACLE_SHA, 'Frozen local-only exact numerical oracle')
    return c.arrays(raw)


def fraction_word(word):
    word = int(word)
    exponent = (word >> 23) & 255
    mantissa = word & 0x7fffff
    c.need(exponent != 255 and (exponent != 0 or mantissa == 0), 'Exact FP32 normal-or-zero decoding')
    if exponent == 0:
        return Fraction(0)
    mantissa |= 1 << 23
    if word >> 31:
        mantissa = -mantissa
    power = exponent-150
    return Fraction(mantissa << power) if power >= 0 else Fraction(mantissa, 1 << -power)


def numerical(output_history, inputs, oracle):
    c.need(output_history.shape == (25,40,6) and output_history.dtype == np.dtype('<u4'), 'All6000 numerical output ABI')
    c.regular(output_history)
    for prefix in ('seed', 'geometric'):
        new_old, old_new = (oracle[prefix+'_'+name] for name in ('new_to_old', 'old_to_new'))
        for p in (new_old, old_new):
            c.need(p.dtype == np.dtype('<i8') and p.shape == (3000,) and np.array_equal(np.sort(p), np.arange(3000)), 'Authenticated permutation ABI')
        c.need(np.array_equal(new_old[old_new], np.arange(3000)), 'Permutation inverse')
    for name in ('source_original_raw_bits','effective_original_bits','source_sdk_raw_bits','effective_sdk_bits'):
        c.need(oracle[name].shape == (3000,2) and oracle[name].dtype == np.dtype('<u4'), 'Oracle input ABI '+name)
    incoming = inputs['input_bits'].reshape(1000,6)
    sdk_inputs = np.column_stack((incoming[:,:3].ravel(), incoming[:,3:].ravel()))
    c.need(np.array_equal(sdk_inputs, oracle['source_sdk_raw_bits']), 'Exact source input binding')
    c.need(np.array_equal(c.canonical(sdk_inputs), oracle['effective_sdk_bits']), 'Exact effective input binding')
    old_new = oracle['seed_old_to_new']
    c.need(np.array_equal(oracle['source_sdk_raw_bits'][old_new], oracle['source_original_raw_bits']) and
           np.array_equal(oracle['effective_sdk_bits'][old_new], oracle['effective_original_bits']), 'Inverse seed mapping binds both original inputs')
    for name in ('exact_sum_numerators','abs_sum_numerators','product_grid_exponents'):
        c.need(oracle[name].shape == (3000,2), 'Exact oracle shape '+name)
    c.need(oracle['product_grid_exponents'].dtype == np.dtype('<i4') and
           np.all(oracle['product_grid_exponents'] >= -126) and np.all(oracle['product_grid_exponents'] <= 126), 'Certified non-subnormal product grid')
    output = output_history.reshape(1000,6)
    seed_bits = np.column_stack((output[:,:3].ravel(), output[:,3:].ravel()))
    original = seed_bits[old_new]
    worst_ratio, worst_error = Fraction(0), Fraction(0)
    failures = []
    for row in range(3000):
        for epoch in range(2):
            grid = int(oracle['product_grid_exponents'][row,epoch])
            factor = Fraction(1 << grid) if grid >= 0 else Fraction(1, 1 << -grid)
            exact_sum = int(oracle['exact_sum_numerators'][row,epoch])*factor
            absolute_sum = int(oracle['abs_sum_numerators'][row,epoch])*factor
            c.need(absolute_sum >= abs(exact_sum), 'Consistent exact absolute sum')
            bound = Fraction(117, (1<<24)-117)*absolute_sum
            error = abs(fraction_word(original[row,epoch])-exact_sum)
            if error > bound:
                failures.append([row,epoch+1])
            worst_error = max(worst_error,error)
            if bound:
                worst_ratio = max(worst_ratio,error/bound)
    c.need(not failures, 'All6000 exact gamma117 entries; failures '+str(failures[:8]))
    return dict(all6000_exact_gamma117_accepted=True, entries=6000,
                rule='exact |FP32 output - exact dot| <= 117/(2^24-117) * exact absolute-product sum',
                max_absolute_error=float(worst_error), max_error_over_bound=float(worst_ratio),
                output_inverse_seed_mapping_verified=True, bitwise_Neumaier_equivalence_claimed=False)


def check_operations(meta):
    rows = c.plan()
    expected = [('constructor',{}),('load',{}),('run',{})]
    expected += [('d2h',r) for r in rows if r['key'].startswith('initial_')]
    for name in ('input_bits','run_config'):
        expected.append(('h2d',dict(symbol=name,extent=c.DYNAMIC[name][0],kind='u4',x=0,y=0,width=c.W,height=c.H)))
    expected += [('d2h',r) for r in rows if r['key'].startswith('prepared_')]
    expected.append(('launch',dict(symbol='start')))
    expected += [('d2h',r) for r in rows if r['key'].startswith('final_')]
    expected.append(('stop',{}))
    ops = meta['operations']
    c.need(len(ops) == len(expected), 'Closed operation census')
    for actual,(name,details) in zip(ops,expected):
        c.need(actual['operation'] == name and actual['complete'] is True and 'error' not in actual, 'Completed ordered operation '+name)
        c.need(set(actual) == {'operation','complete','host_seconds'} | set(details), 'Closed operation fields '+name)
        c.need(all(actual[k] == v for k,v in details.items()), 'Exact transfer/launch geometry '+name)
        c.need(isinstance(actual['host_seconds'],(int,float)) and np.isfinite(actual['host_seconds']) and actual['host_seconds'] >= 0, 'Finite host duration')
    events = meta['events']
    c.need(len(events) == 2*len(ops), 'Both host boundary events for every operation')
    previous = -1
    for i,op in enumerate(ops):
        for j,stage in enumerate(('begin','end')):
            event = events[2*i+j]
            c.need(event['operation'] == op['operation'] and event['stage'] == stage and
                   event['key'] == op.get('key') and event['symbol'] == op.get('symbol'), 'Event binds exact operation')
            elapsed = event['host_elapsed_seconds']
            c.need(isinstance(elapsed,(int,float)) and np.isfinite(elapsed) and elapsed >= previous, 'Monotone host event log')
            previous = elapsed


def audit(folder, fixture, matrix_path, admission_path, admission_sha):
    folder, fixture = Path(folder), Path(fixture)
    admission_raw = c.read(admission_path)
    c.need(c.identity(admission_raw)['sha256'] == admission_sha, 'Explicit frozen admission SHA')
    admission = c.check_admission(c.closed_json(admission_raw))
    inputs,matrix,manifest = c.load_inputs(fixture,matrix_path)
    oracle = load_oracle(fixture,manifest)
    result_raw,meta_raw = c.read(folder/'result.json'),c.read(folder/'capture.json')
    result,meta = c.closed_json(result_raw),c.closed_json(meta_raw)
    c.verify_session(result)
    c.need(meta['result'] == result and result['provenance'] == admission, 'Host session bound to actual compile admission')
    rows = c.plan()
    c.need(meta['read_plan'] == rows and len(meta['records']) == len(rows), 'Exact closed read plan')
    c.need(result['capture']['path'] == 'capture.npz', 'Canonical aggregate path')
    raw = c.read(folder/'capture.npz')
    c.need(c.identity(raw) == {k:result['capture'][k] for k in ('bytes','sha256')}, 'Exact aggregate capture identity')
    capture = c.arrays(raw)
    raw_dir = folder/'raw'
    c.need(raw_dir.is_dir() and not raw_dir.is_symlink(), 'Raw directory')
    paths = list(raw_dir.iterdir())
    c.need(all(p.is_file() and not p.is_symlink() for p in paths) and
           {p.name for p in paths} == {r['key']+'.npz' for r in rows}, 'Closed regular raw files')
    for row,record in zip(rows,meta['records']):
        c.need(set(record) == set(row) | {'path','complete','bytes','sha256'}, 'Closed raw record')
        c.need(all(record[k] == v for k,v in row.items()) and record['complete'] is True and
               record['path'] == 'raw/'+row['key']+'.npz', 'Canonical complete raw record')
        raw = c.read(folder/record['path'])
        c.need(c.identity(raw) == {k:record[k] for k in ('bytes','sha256')}, 'Raw byte identity')
        pair = c.arrays(raw)
        c.need(set(pair) == {'wire_u32','values'}, 'Closed raw array set')
        decoded = c.decode(pair['wire_u32'],row)
        c.need(pair['values'].dtype == decoded.dtype and pair['values'].shape == decoded.shape and
               np.array_equal(decoded,pair['values']) and np.array_equal(decoded,capture[row['key']]), 'Every raw word joins aggregate')
    check_operations(meta)
    protocol = c.check_capture(capture,inputs,matrix)
    numeric = numerical(capture['final_output_history_bits'],inputs,oracle)
    c.need(c.read(admission_path) == admission_raw and c.read(folder/'result.json') == result_raw and
           c.read(folder/'capture.json') == meta_raw, 'Stable admission/session metadata across audit')
    return dict(status='PASS_LOCAL_SDK_TWO_H_RAW_AUDIT_PENDING_OUTER_CUSTODY',arm='sdk',
                source_manifest_sha256=c.SOURCE_SHA,fixture_manifest_sha256=c.FIXTURE_SHA,
                local_oracle_sha256=ORACLE_SHA,admission=c.identity(admission_raw),session_result=c.identity(result_raw),
                session_metadata=c.identity(meta_raw),execution_policy=c.POLICY,fault_model=c.FAULT_MODEL,
                **protocol,**numeric,external_receipt_ack_fatal_and_source_ELF_binding_required=True,
                native_execution_proven=False,performance_claimed=False,full_solver_executed=False,physical_hardware_execution=False,
                source_identities={p:c.identity(c.read(Path(__file__).parent/p)) for p in ('audit.py','contract.py')})


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('capture','fixture','matrix','admission','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--admission-sha256',required=True)
    a = p.parse_args()
    value = audit(a.capture,a.fixture,a.matrix,a.admission,a.admission_sha256)
    with a.output.open('x',encoding='utf8') as out:
        json.dump(value,out,indent=2,allow_nan=False)
    print(json.dumps(value))
