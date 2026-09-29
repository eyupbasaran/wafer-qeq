"""Local replay of tiny I/O diagnostic; no QEq/operator numerical claim."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np
from audit_runtime import authenticate, verify_compiled_provenance, read, sha, need


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--attempt',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    a.output.mkdir(exist_ok=False)
    result=dict(status='FAIL_IO_DIAGNOSTIC_AUDIT',numerical_operator_qualified=False)
    try:
        root,transport,package=authenticate(a.attempt)
        verify_compiled_provenance(root,package)
        op=read(root/'operation.json');custody=read(root/'logs/runtime.status.json')
        need(op['status']=='PASS_CONTROL_SYMBOL_IO_ONLY' and op['compile_invocations']==0
             and op['runtime_sessions_requested']==1 and op['entrypoint_calls']==0,'Diagnostic only completed')
        need(custody['status']=='PASS_COMMAND' and custody['known_terminated'] is True
             and custody['returncode']==0 and custody['termination'] is None,'Runtime clean termination')
        before=read(root/'prelaunch-memory.json')
        need(before==read(root/'provenance/compile-memory.json'),'Original static memory record')
        spec=importlib.util.spec_from_file_location('io_diagnostic_elf_audit',root/'elf_gate.py')
        elf=importlib.util.module_from_spec(spec);sys.modules[spec.name]=elf;spec.loader.exec_module(elf)
        need(elf.recheck(root/'build',before,before['expected_params'])==read(root/'postruntime-memory.json'),
             'Original images unchanged; generated auxiliaries inventoried')
        output=root/'output';capture=read(output/'capture.json');driver=read(output/'result.json')
        need(driver['status']=='PASS_CONTROL_SYMBOL_IO_ONLY' and driver['entrypoint_calls']==0
             and driver['full_matrix_uploads']==0 and driver['words_checked']==18002,'Driver diagnostic contract')
        need(capture['primary_error'] is None and capture['stop_error'] is None
             and capture['runtime_stopped'] is True and capture['entrypoint_calls']==0,'Clean capture closure')
        stages=[('one-pe','run_config',1,1,2),('all-pes','run_config',40,25,2),
                ('matrix-prefix16','mat_vals_buf',40,25,16)]
        expected_ops=[dict(operation=kind,label=label,symbol=symbol,x=0,y=0,width=w,height=h,length=n,complete=True)
                      for label,symbol,w,h,n in stages for kind in ('h2d','d2h')]
        need(capture['operations']==expected_ops,'Exact six-transfer/no-entrypoint sequence')
        need(len(capture['records'])==3,'Three raw records')
        for (label,symbol,w,h,n),record in zip(stages,capture['records']):
            need(record['label']==label and record['path']=='raw/'+label+'.npz'
                 and record['complete'] is True and record['exact'] is True,'Exact raw label and completion')
            p=output/record['path']
            need(p.stat().st_size==record['bytes'] and sha(p)==record['sha256'],'Raw bytes')
            with np.load(p,allow_pickle=False) as z:
                need(set(z.files)=={'expected','actual'},'Raw array closure')
                actual=z['actual'].copy();stored_expected=z['expected'].copy()
            expected=np.empty((h,w,n),dtype='f4' if label=='matrix-prefix16' else 'u4')
            for y in range(h):
                for x in range(w):
                    if label=='one-pe':expected[y,x]=[0x13579bdf,0x2468ace0]
                    elif label=='all-pes':expected[y,x]=[0xa1000000|(40*y+x),0x5effffff^(40*y+x)]
                    else:
                        for j in range(n):expected[y,x,j]=1+4096*y+64*x+j
            need(actual.shape==expected.shape and actual.dtype==expected.dtype
                 and actual.tobytes()==expected.tobytes()==stored_expected.tobytes(),'Independent exact payload: '+label)
        result=dict(status='PASS_EXACT_BUILD_SMALL_IO_DIAGNOSTIC',words_checked=18002,
                    roundtrips=3,compute_pes_reached=1000,entrypoint_calls=0,
                    numerical_operator_qualified=False,full_solver_executed=False,
                    retrieval_receipt_sha256=transport['receipt_sha256'],
                    conclusion='Small control and matrix-prefix transfers work on the exact compiled geometry. This neither measures full-matrix transfer completion nor qualifies H outputs.')
    except Exception as exc:result['error']=repr(exc)
    with (a.output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':raise SystemExit(main())
