"""Local-only pinned adapter of the tested matched compile controls; never launches."""
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'matched_ordinary_compile_v1'
PINS={'control.py':'b2274aed3f336c55bcda59de22eb1d0e9e9dfd1ab3fa5c6ee63495b2afb05559',
      'remote.py':'d0fb0d5aa31a896d2af31751271b0d2406e41efb4160127aa458fa38a04ffa6a',
      'test_control.py':'8c128f05d856262ab3ef123eaf80a1feda25cbe5a3e524598c815f4f7d691671'}
OLD='14756e8237099890ecd78241b5acf25587ad8c1799c75640751f6b9245f51b3b'
REPEAT='8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a'
PAIR='''
def verify_pair(candidate,reference,initializer):
    need(candidate['original_sources']==reference['original_sources']==initializer['sources'],
         'Repeat and one-call parent bind unchanged original source inventory')
    need(candidate['parent_manifest_sha256']==COMPENSATED_SHA
         and candidate['parent_sources']==reference['sources'],
         'Repeat candidate binds exact compensated one-call parent')
    names=set(candidate['sources'])
    need(len(names)==1009 and names==set(reference['sources'])==set(initializer['sources']),
         'Complete repeat source inventories')
    need({n for n in names if candidate['sources'][n]!=reference['sources'][n]}
         =={'hypersparse_spmv/pe.csl','kernel.csl'},'Only the two reviewed admission/comment files differ')
    need({n for n in names if candidate['sources'][n]!=initializer['sources'][n]}
         =={'hypersparse_spmv/pe.csl','kernel.csl'},'Only PE and kernel differ from original')
    need(candidate['sequence']==[{'epoch':1,'mode':0,'input':'q55'},
         {'epoch':2,'mode':0,'input':'q48'},{'epoch':3,'mode':0,'input':'q55'}],
         'Exactly the reviewed three ordinary calls')
    need(candidate['arithmetic_reset_status_routing_and_protocol_unchanged'] is True
         and candidate['all1000_matrix_initializers_byte_identical'] is True
         and type(candidate['extra_declared_data_bytes']) is int and candidate['extra_declared_data_bytes']==0,
         'Admission-only source derivation with unchanged data and arithmetic')
'''

def need(ok,label):
    if not ok:raise ValueError(label)

def once(text,old,new):
    need(text.count(old)==1,'Unique adapter anchor: '+old[:100]);return text.replace(old,new,1)

def function(text,name,next_name,replacement):
    start=text.index('def '+name+'(');end=text.index('def '+next_name+'(',start)
    return text[:start]+replacement.strip()+'\n\n'+text[end:]

def derive(name,raw):
    need(hashlib.sha256(raw).hexdigest()==PINS[name],'Authenticated tested parent '+name)
    text=raw.decode()
    text=text.replace('PASS_COMPILED_MATCHED_ORDINARY_OPERATOR','PASS_COMPILED_COMPENSATED_REPEAT_OPERATOR')
    text=text.replace(OLD,REPEAT)
    text=text.replace('matched-ordinary-spmv-compile-v1','compensated-repeat-spmv-compile-v1')
    text=text.replace('qeq-matched-ordinary-spmv-20260923-compile-v1','qeq-compensated-repeat-spmv-20260923-compile-v1')
    if name in ('control.py','remote.py'):
        text=function(text,'verify_pair','package_paths' if name=='control.py' else 'verify_sources',PAIR)
        text=text.replace('Exact matched ordinary source manifest','Exact compensated repeat source manifest')
        text=text.replace('Exact reviewed matched ordinary candidate','Exact reviewed compensated repeat candidate')
        text=text.replace('Exactly two reviewed arithmetic/admission files changed','Exactly two reviewed PE/kernel files differ from original')
        if name=='control.py':
            text=once(text,'Guarded matched ordinary compile control.','Guarded compensated three-call source compile control.')
            text=once(text,'ROOT=HERE.parents[1]','ROOT=HERE.parents[2]')
            text=once(text,"PRIOR=ROOT/'continuation_research_20260923/compensated_checkpoint_screen_v1/runtime_control_v1'",
                "PRIOR=ROOT/'continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/runtime_control_v1'")
            text=once(text,"CANDIDATE=ROOT/'continuation_research_20260923/matched_ordinary_candidate_v1'",
                "CANDIDATE=ROOT/'continuation_research_20260923/compensated_repeat_v1/source_tools'")
            text=once(text,"PRIOR_JOB='qeq-compensated-checkpoint55-runtime-v1-20260923'",
                "PRIOR_JOB='qeq-matched-ordinary-checkpoint55-runtime-v1-20260923'")
            text=once(text,"PRIOR_NAMESPACE='/home/ubuntu/qeq-compensated-checkpoint55-20260923-runtime-v1'",
                "PRIOR_NAMESPACE='/home/ubuntu/qeq-matched-ordinary-checkpoint55-20260923-runtime-v1'")
            text=once(text,"        'matched-changes.diff':CANDIDATE/'candidate-v1/matched-changes.diff',\n",'')
            text=once(text,"    need(t.item(t.regular_bytes(paths['changes.diff']))==cm['diff']\n         and t.item(t.regular_bytes(paths['matched-changes.diff']))==cm['matched_compensated_diff'],\n         'Exact reviewed source diffs')",
                "    need(t.item(t.regular_bytes(paths['changes.diff']))==cm['diff'],'Exact reviewed repeat source diff')")
            text=once(text,"        'candidate-transform-tests':CANDIDATE/'tests-transform-v1/result.json',\n        'candidate-generated-tests':CANDIDATE/'tests-generated-v1/result.json',",
                "        'candidate-source-tests':CANDIDATE/'tests-v1/result.json',")
            text=once(text,"('tests-v1/result.json','candidate-transform-tests','candidate-generated-tests',\n                 'candidate-derivation-capture')",
                "('tests-v1/result.json','candidate-source-tests','candidate-derivation-capture')")
            text=once(text,'# Ordinary numerical rejection is a valid control result, not a preparation failure.',
                '# A matched ordinary numerical rejection remains a valid acknowledged predecessor; this operation only compiles.')
        else:
            text=once(text,'One bounded full 40x25 matched ordinary control compile; no runtime.',
                'One bounded full 40x25 compensated three-call source compile; no runtime.')
            text=once(text,"    need(identity(root/'changes.diff')==candidate['diff']\n         and identity(root/'matched-changes.diff')==candidate['matched_compensated_diff'],'Exact reviewed source diffs')",
                "    need(identity(root/'changes.diff')==candidate['diff'],'Exact reviewed repeat source diff')")
    else:
        text=once(text,"for name in derive.PINS:\n", "for name in ('control.py','remote.py'):\n")
        text=once(text,"                         {'hypersparse_spmv/pe.csl'})","                         {'hypersparse_spmv/pe.csl','kernel.csl'})")
        text=once(text,"for name in ('kernel.csl','matrix/pe_0000.csl','hypersparse_spmv/layout.csl'):",
            "for name in ('matrix/pe_0000.csl','hypersparse_spmv/layout.csl'):")
        text=text.replace("altered['matched_compensated_manifest_sha256']", "altered['parent_manifest_sha256']")
        text=once(text,"self.assertIn('Ordinary numerical rejection is a valid control result',text)",
            "self.assertIn('A matched ordinary numerical rejection remains a valid acknowledged predecessor',text)")
        text=once(text,"        self.assertIn(\"identity(root/'matched-changes.diff')==candidate['matched_compensated_diff']\",remote)",
            "        self.assertIn(\"identity(root/'changes.diff')==candidate['diff']\",remote)\n"
            "        self.assertNotIn('matched-changes.diff',remote)")
        text=once(text,"    def test_closed_compile_receipt_and_tamper(self):",'''
    def test_sequence_and_arithmetic_lineage_are_fixed(self):
        cm=json.loads((c.CANDIDATE/'candidate-v1/manifest.json').read_bytes())
        ref=json.loads((c.COMPENSATED/'candidate-v1/manifest.json').read_bytes())
        im=json.loads((c.ORIGINAL/'initializer-manifest.json').read_bytes())
        for change in ({'sequence':[]},{'extra_declared_data_bytes':True},
            {'arithmetic_reset_status_routing_and_protocol_unchanged':False},
            {'all1000_matrix_initializers_byte_identical':False}):
            altered=copy.deepcopy(cm);altered.update(change)
            for verifier in (c.verify_pair,c.r.verify_pair):
                with self.assertRaises(ValueError):verifier(altered,ref,im)
        self.assertEqual(c.PRIOR_JOB,'qeq-matched-ordinary-checkpoint55-runtime-v1-20260923')
        self.assertEqual(c.CANDIDATE_SHA,'8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a')

    def test_closed_compile_receipt_and_tamper(self):''')
    compile(text,name,'exec');return text.encode()

def main():
    source={name:(BASE/name).read_bytes() for name in PINS}
    outputs={name:derive(name,raw) for name,raw in source.items()}
    need(not any((HERE/name).exists() for name in (*outputs,'changes.diff','derivation.json')),'Fresh additive outputs')
    diff=''.join(''.join(difflib.unified_diff(source[n].decode().splitlines(True),outputs[n].decode().splitlines(True),
        fromfile='matched-ordinary-compile/'+n,tofile='compensated-repeat-compile/'+n)) for n in PINS).encode()
    for name,raw in {**outputs,'changes.diff':diff}.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    result=dict(status='PASS_LOCAL_REPEAT_COMPILE_ADAPTER_ONLY',network_connections=0,compile_invocations=0,
        runtime_invocations=0,parent_sha256=PINS,candidate_manifest_sha256=REPEAT,
        outputs={n:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for n,v in outputs.items()},
        diff=dict(bytes=len(diff),sha256=hashlib.sha256(diff).hexdigest()),
        requires_explicit_actual_matched_ordinary_runtime_receipt_and_ack=True)
    with (HERE/'derivation.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
