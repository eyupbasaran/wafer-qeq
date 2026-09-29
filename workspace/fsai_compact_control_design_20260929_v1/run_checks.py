"""Bounded local test receipt; no network, compiler, SDK runtime, or VM calls."""
from datetime import datetime,timezone
import json, os, subprocess, sys, time
from derive import H,R,ident,jsave,END

def main():
    assert (END-datetime.now(timezone.utc)).total_seconds()>180
    out=H/'checks-v1';out.mkdir();started=time.monotonic()
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
    command=[sys.executable,'-B','-m','unittest','discover','-s',str(H),'-p','test_design.py','-v']
    jsave(out/'intent.json',dict(command=command,timeout_seconds=120,VM_actions=0))
    with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
        p=subprocess.run(command,cwd=R,env=env,stdout=stdout,stderr=stderr,timeout=120,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    result=dict(status='PASS_LOCAL_SOURCE_TESTS' if p.returncode==0 else 'FAIL_LOCAL_SOURCE_TESTS',
        returncode=p.returncode,created_utc=datetime.now(timezone.utc).isoformat(),
        stdout=ident((out/'stdout.txt').read_bytes()),stderr=ident((out/'stderr.txt').read_bytes()),
        wall_seconds=time.monotonic()-started,
        scope='18 top-level tests, including a nested six-test inherited source-contract suite; same author',
        compiler_or_runtime_proof=False,independent_external_review=False)
    jsave(out/'result.json',result);print(json.dumps(result));assert p.returncode==0
    # Revalidate ALL frozen E3b and E3c namespace files, not just their source.
    ancestors={}
    for ns,pin in [('fsai_native_compile_20260929_v1','64f84015f963f33c2bf1a7905eb193fcea57102d451cba4ca110a8ba8cbe7f5e'),
                   ('fsai_native_compile_20260929_v2','6135aca1c3b5897ca621eb243e2cdef68d8130c8b610734db695c88034c1592b')]:
        root=R/ns;m=root/'SHA256_MANIFEST.json'
        assert ident(m.read_bytes())['sha256']==pin
        records=json.loads(m.read_bytes())['files']
        for name,expected in records.items(): assert ident((root/name).read_bytes())==expected,(ns,name)
        ancestors[ns]=dict(manifest_sha256=pin,verified_files=len(records))
    jsave(out/'ancestor-preservation.json',dict(status='PASS_ALL_FROZEN_ANCESTOR_BYTES',namespaces=ancestors))

if __name__=='__main__':main()
