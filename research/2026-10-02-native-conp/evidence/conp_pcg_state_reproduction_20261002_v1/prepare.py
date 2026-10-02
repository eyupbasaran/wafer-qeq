"""Mechanical whole-function extraction and preregistered synthetic fixture generation."""
import hashlib
import json
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'conp_neutrality_feasibility_20261002_v1/upstream/src_mod/fix_conp_ME.cpp'

def sha(b): return hashlib.sha256(b).hexdigest()
def word(x): return struct.pack('>d', x).hex()
def save(path, text):
    with path.open('x', encoding='utf-8', newline='\n') as f: f.write(text)

def main():
    raw = SOURCE.read_bytes()
    assert sha(raw) == '9093a36c03e7c034f6b2badf66ca23c89572f12b3e18029f581788f4b258e66d'
    text = raw.decode()
    parts = []
    for sig in ['void FixConpGA::update_charge_pcg()', 'void FixConpGA::pcg_Matrix_Residual(', 'int FixConpGA::reset_nonzero()']:
        assert text.count(sig) == 1
        start = text.index(sig)
        # All selected functions have a column-zero closing brace. Preserve trailing comment.
        match = re.search(r'^}[^\n]*\n', text[start:], re.M)
        assert match
        body = text[start:start+match.end()]
        parts.append({'signature':sig, 'line':text[:start].count('\n')+1, 'sha256':sha(body.encode()), 'body':body})
    original = '\n'.join(p['body'] for p in parts)
    old = 'PE_ij_local += qtmp * B0_next[i];'
    new = 'PE_ij_local += q_store_arr[iseq] * B0_next[i];'
    assert original.count(old) == 1
    repaired = original.replace(old, new)
    save(ROOT/'original.inc', original)
    save(ROOT/'repaired.inc', repaired)
    cases = []
    for n in [4,16]:
        for kind in ['diagonal','coupled']:
            # Strict diagonal dominance with positive diagonal proves SPD here.
            A = [[0.0]*n for _ in range(n)]
            for i in range(n):
                A[i][i] = 1.0 + (i % 4)*0.5
                if kind == 'coupled' and i:
                    A[i][i-1] = A[i-1][i] = 0.125
            target = [((i*5)%9-4)/32.0 for i in range(n)]
            for warm in [False,True]:
                q0 = [x*0.75+(i%3-1)/128.0 for i,x in enumerate(target)] if warm else [0.0]*n
                for extname in ['nonzero','zero']:
                    external = [((i*3)%7-3)/16.0 for i in range(n)] if extname=='nonzero' else [0.0]*n
                    rhs = [sum(A[i][j]*target[j] for j in range(n))+external[i] for i in range(n)]
                    for tol in [1e-6,1e-8]:
                        name = f'{kind}_{n}_{"warm" if warm else "cold"}_{extname}_{word(tol)}'
                        cases.append(dict(name=name,n=n,A=A,target=target,q0=q0,external=external,rhs=rhs,tolerance=tol))
    lines = [str(len(cases))]
    for c in cases:
        lines.append(f"{c['name']} {c['n']} {word(c['tolerance'])}")
        for field in ['A','q0','external','rhs','target']:
            values = [x for row in c[field] for x in row] if field=='A' else c[field]
            lines.append(' '.join(word(v) for v in values))
    save(ROOT/'fixtures.txt','\n'.join(lines)+'\n')
    save(ROOT/'manifest.json',json.dumps({'source_sha256':sha(raw),'extracts':[{k:v for k,v in p.items() if k!='body'} for p in parts],
         'repair':{'old':old,'new':new,'occurrences':1},'cases':len(cases),'fixtures_sha256':sha((ROOT/'fixtures.txt').read_bytes()),
         'original_sha256':sha(original.encode()),'repaired_sha256':sha(repaired.encode()),
         'harness_sha256':sha((ROOT/'harness.cpp').read_bytes())},indent=2)+'\n')
    print(json.dumps({'cases':len(cases),'extracts':len(parts),'created':True}))

if __name__=='__main__': main()
