"""ABI/counter-only adaptation of the preserved strict terminal auditor."""
import ast,difflib,json
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'strict_full_progress_runtime_v1'
def function(s,name):return ast.get_source_segment(s,next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name))
def outputs():
    source=(PARENT/'audit.py').read_bytes()
    # Its exact parent is reproducible from the frozen selective auditor + kernel pin.
    older=(HERE.parent/'selective_exact_full_runtime_v1/audit.py').read_bytes()
    derive.need(derive.identity(older)['sha256']=='c4d2fd7f102180f9a74b60f97835cec0647f8fdc3b302e395e548ac58add1ac2','Reviewed original auditor')
    expected=older.decode().replace('110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626',derive.PARENT_KERNEL).encode()
    derive.need(source==expected,'Exact strict auditor source')
    new=source.decode();new=derive.once(new,derive.PARENT_KERNEL,derive.identity(derive.source())['sha256'])
    new=derive.once(new,'13:1,23:5','13:1,23:6')
    new=derive.once(new,'S==11*K+9*C+5 and Q==1+K+C and 9*K+4*C+2<=D<=9*K+5*C+2',
        'S==5*K+12*C+5 and Q==1+K+C and 4*K+5*C+2<=D<=4*K+6*C+2')
    new=new.replace('ABI5','ABI6').replace('P2 scalar ledger','Known residual-update scalar ledger')
    # Numerics and input/reference/coordinate handling are exactly unchanged.
    for name in ('load_problem','audit_terminal'):
        derive.need(function(source.decode(),name)==function(new,name),'Unchanged independent endpoint and conditional replay '+name)
    tests=(PARENT/'test_audit.py').read_text()
    tests=derive.once(tests,'S=15 if zero else 11*K+9*C+5;D=6 if zero else 9*K+5*C+2',
        'S=15 if zero else 5*K+12*C+5;D=6 if zero else 4*K+6*C+2')
    tests=derive.once(tests,'trigger,K,S,D,Q,0,1,5],dtype','trigger,K,S,D,Q,0,1,6],dtype')
    tests=derive.once(tests,"a.HERE.parent/'strict_full_progress_source_v1/candidate-v1/source'","a.HERE/'review-v1/source'")
    tests=tests.replace('ABI5','ABI6')
    return {'audit.py':new.encode(),'test_audit.py':tests.encode()}
def generate():
    values=outputs();derive.need(all(not(HERE/n).exists() for n in values),'Exclusive ABI6 auditor source')
    for n,v in values.items():
        compile(v,n,'exec')
        with (HERE/n).open('xb') as f:f.write(v)
    diff=''.join(''.join(difflib.unified_diff((PARENT/n).read_text().splitlines(True),raw.decode().splitlines(True),fromfile='strict-ABI5/'+n,tofile='residual-update-ABI6/'+n)) for n,raw in values.items())
    with (HERE/'audit.diff').open('x') as f:f.write(diff)
    print(json.dumps({n:derive.identity(v) for n,v in values.items()},indent=2))
if __name__=='__main__':generate()
