"""Source-only checked natural-CSL arithmetic comparator; no remote calls."""
import argparse,difflib,hashlib,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'candidate-v1'
PINS={'dense':'d6947ed068ce1703450901c6e6571d437da7f09d765267eb786eeea049d1e69b',
      'sparse':'61bd63606db44cc1cc217b8d986e02b06b5b2c8942287dedeaae30f09c2b30c6'}

def need(v,s):
    if not v:raise ValueError(s)
def ident(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def function(source,name):
    start=source.index('fn '+name+'(');at=source.index('{',start);depth=1;end=at+1
    while depth:depth+=(source[end]=='{')-(source[end]=='}');end+=1
    return source[start:end]
def transform(source):
    old_add=function(source,'fp_add');old_mul=function(source,'fp_mul')
    new_add='fn fp_add(a: f32, b: f32) f32 {\n    const value: f32 = a + b;\n    return checked(value);\n}'
    new_mul='fn fp_mul(a: f32, b: f32) f32 {\n    const value: f32 = a * b;\n    return checked(value);\n}'
    source=source.replace(old_add,new_add,1).replace(old_mul,new_mul,1)
    a=source.index('var aa = @zeros([1]f32);');b=source.index('fn fp_add(',a)
    declarations=source[a:b]
    expected_names={'aa','ab','ac','ad','bd','cd','dst','src0','src1'}
    need(set(re.findall(r'^(?:var|const) ([a-z0-9_]+)',declarations,re.M))==expected_names,'Only unused scalar scratch and DSR declarations')
    source=source[:a]+source[b:]
    return source,{'old_add':old_add,'old_mul':old_mul,'new_add':new_add,'new_mul':new_mul,'removed_declarations':declarations}
def restore(source,changes):
    source=source.replace(changes['new_add'],changes['removed_declarations']+changes['old_add'],1)
    return source.replace(changes['new_mul'],changes['old_mul'],1)
def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
def run(output):
    output=Path(output);need(not output.exists(),'Fresh preview namespace');output.mkdir(parents=True)
    results=[]
    for arm in ('dense','sparse'):
        base=PARENT/arm;raw=(base/'manifest.json').read_bytes();need(ident(raw)['sha256']==PINS[arm],'Frozen parent '+arm)
        m=json.loads(raw);target=output/arm;changes=None
        for name,pin in m['sources'].items():
            original=(base/'source'/name).read_bytes();need(ident(original)==pin,'Exact parent source '+name)
            generated=original
            if name=='kernel.csl':
                text,changes=transform(original.decode());need(restore(text,changes)==original.decode(),'Exact reversible scoped transformation')
                generated=text.encode()
                write(target/'kernel.diff',''.join(difflib.unified_diff(original.decode().splitlines(True),text.splitlines(True),fromfile='explicit_dsr/kernel.csl',tofile='plain_csl/kernel.csl')).encode())
            write(target/'source'/name,generated)
            m['sources'][name]=ident(generated)
        m['parent_manifest']={'bytes':len(raw),'sha256':PINS[arm]}
        m['arithmetic']='checked plain CSL f32 + and *; unchanged Neumaier source order; native bit-equivalence unqualified'
        m['arithmetic_variant']='natural-csl-checked-v1'
        m['native_qualified']=False
        write(target/'manifest.json',(json.dumps(m,indent=2,sort_keys=True)+'\n').encode())
        write(target/'transformation.json',(json.dumps(changes,indent=2,sort_keys=True)+'\n').encode())
        results.append({'arm':arm,'manifest':ident((target/'manifest.json').read_bytes()),'kernel':m['sources']['kernel.csl']})
    write(output/'result.json',(json.dumps({'status':'SOURCE_ONLY_NATURAL_ARITHMETIC_PREVIEW','variants':results,'compiled':False,'native_equivalence':False,'speed_claimed':False},indent=2)+'\n').encode())
    print(json.dumps(results))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.output)
