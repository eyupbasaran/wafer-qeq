"""Input-only tags and authenticated compiled metadata. Never computes expected outputs."""
import argparse,importlib.util,io,json
from pathlib import Path
import numpy as np
import contract as c
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'concurrent_halo_native_v2/review-v1'
FIXTURE=HERE.parent/'concurrent_halo_native_v1/fixture.py'
FIXTURE_SHA='14668640636a7a1765f760b2e3fa4af42e14b754c7fdb75c57762d493680c801'
def arrays():
    raw=c.read(SOURCE/'manifest.json');c.need(c.identity(raw)['sha256']==c.CANDIDATE_SHA,'Frozen corrected source')
    m=c.closed_json(raw);c.need(m['sources']['kernel.csl']['sha256']==c.KERNEL_SHA,'Exact protocol kernel')
    raw=c.read(SOURCE/'metadata.npz');c.need(c.identity(raw)['sha256']==c.METADATA_SHA,'Exact metadata bytes')
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:a={('rank_prefix' if n=='local_rank_prefix' else n):z[n].reshape(3,4,-1).copy() for n in z.files}
    raw=c.read(FIXTURE);c.need(c.identity(raw)['sha256']==FIXTURE_SHA,'Exact input-tag producer')
    s=importlib.util.spec_from_file_location('input_tags_only',FIXTURE);f=importlib.util.module_from_spec(s);s.loader.exec_module(f)
    # Only source() is called: no schedule, product, expected(), terminal_arrays(), or build().
    a['input_bits']=np.stack([f.source(e,r).reshape(3,4,6) for e,r in c.SEQUENCE])
    a['run_config']=np.stack([np.broadcast_to(np.array([e,r],dtype='u4'),(3,4,2)).copy() for e,r in c.SEQUENCE])
    c.input_arrays(a);return a
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();a=arrays()
    args.output.mkdir(parents=True,exist_ok=False);b=io.BytesIO();np.savez_compressed(b,**a);raw=b.getvalue()
    with (args.output/'inputs.npz').open('xb') as out:out.write(raw)
    m=dict(schema='small-halo-input-only-v1',candidate_manifest_sha256=c.CANDIDATE_SHA,source_kernel_sha256=c.KERNEL_SHA,
        compiled_metadata_archive_sha256=c.METADATA_SHA,input_tag_producer_sha256=FIXTURE_SHA,numerical_outputs_in_archive=False,
        archive=c.identity(raw),arrays={n:dict(dtype=v.dtype.str,shape=list(v.shape),**c.identity(v.tobytes())) for n,v in a.items()})
    with (args.output/'manifest.json').open('x') as out:json.dump(m,out,indent=2,allow_nan=False)
    print(json.dumps(dict(status='PASS_INPUT_PREPARATION_ONLY',manifest=c.identity((args.output/'manifest.json').read_bytes()))))
if __name__=='__main__':main()
