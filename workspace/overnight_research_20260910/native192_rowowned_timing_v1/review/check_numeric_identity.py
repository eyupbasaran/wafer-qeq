"""Read-only AST preservation check, with new exclusive evidence."""
from pathlib import Path
import argparse,ast,hashlib,json

ROOT=Path(__file__).resolve().parents[1]
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def functions(path):
    return {node.name:ast.dump(node,include_attributes=False) for node in ast.parse(path.read_text()).body if isinstance(node,ast.FunctionDef)}

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    old=ROOT.parent/'native192_timing_v1/simulator_driver.py';new=ROOT/'simulator_driver.py'
    before={str(path.resolve()):digest(path) for path in (old,new)};left=functions(old);right=functions(new)
    names=('contract','load_fixture','dyadic','numerical','timestamp','sha','write_json','stage','from_wire')
    gates={name:left[name]==right[name] for name in names}
    old_ast=ast.parse(old.read_text());new_ast=ast.parse(new.read_text())
    def assignment(tree,name):
        return next(ast.dump(n.value,include_attributes=False) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
    for name in ('MANIFEST_SHA','SOURCE_SHA','MATRIX','ECHO_ORDER','SEQUENCE','EPOCH_SEQUENCE','PARAMS','GAMMA'):
        gates[name]=assignment(old_ast,name)==assignment(new_ast,name)
    assert before=={str(path.resolve()):digest(path) for path in (old,new)}
    record=dict(status='PASS_IDENTICAL_NUMERICAL_CONTRACT' if all(gates.values()) else 'FAIL',gates=gates,
                source_hashes=before,scope='AST comparison only; no SDK, simulator, source experiment or altered numerical bound')
    with (a.output/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2));return 0 if all(gates.values()) else 1
if __name__=='__main__':raise SystemExit(main())
