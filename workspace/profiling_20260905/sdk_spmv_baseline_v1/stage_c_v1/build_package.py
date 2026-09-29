"""Create one exclusive package from authenticated predecessors and reviewed sources."""
from pathlib import Path
import hashlib
import io
import json
import sys
import tarfile

sys.dont_write_bytecode = True
from common import PREPARATION_SHA, SDK_IMAGE_SHA, inventory, load_numerical_inputs, require, sha, verify_package, verify_records, write_json
from port_wse3 import generate_port

HERE = Path(__file__).resolve().parent
STAGE_A_SHA = 'ba7e046000b83a5794f32d99542d599fde8cb7b78db45a5cd478fa0e07ea20b0'
MEMORY_SHA = '32a14d5eee4632114b3a9f9510c92c89b9ddc3f5f2d18044927f52556bec4f35'
SOURCES = ['common.py','runtime_cli.py','sdk_adapter.py','run_campaign.py','port_wse3.py',
           'build_package.py','remote_ops.py','test_sdk_adapter.py','test_runtime.py',
           'test_port_wse3.py','ARITHMETIC_AND_BUILD_REVIEW.md','PRELAUNCH_REVIEW.md']


def main():
    target = HERE/'package-v1'
    require(not target.exists() and not (HERE/'package-v1.tar.gz').exists(), 'Package already exists')
    before = {n:(HERE/n).read_bytes() for n in SOURCES}
    prep = HERE.parent/'stage_b_v1/preparation-v1'
    require(sha(prep/'preparation.json') == PREPARATION_SHA, 'Stage B pin differs')
    records = json.loads((prep/'preparation.json').read_text())['files']
    verify_records(prep, records)
    require(set(inventory(prep)) == set(records)|{'preparation.json'}, 'Unexpected preparation files')
    stage_a = HERE.parent/'qualification-v1'
    require(sha(stage_a/'qualification.json') == STAGE_A_SHA, 'Stage A pin differs')
    port = generate_port()
    memory = HERE.parents[1]/'multirow_v1/unroll2_v1/package-v1/memory_inspection.py'
    require(sha(memory) == MEMORY_SHA, 'Memory helper differs')
    payload = dict(before)
    payload['memory_inspection.py'] = memory.read_bytes()
    for prefix, source in [('preparation',prep),('stage_a',stage_a)]:
        for name in inventory(source): payload[prefix+'/'+name] = (source/name).read_bytes()
    for name,data in port['sources'].items(): payload['source/'+name] = data
    payload['port-manifest.json'] = (json.dumps(port['manifest'],indent=2,sort_keys=True)+'\n').encode()
    target.mkdir(exist_ok=False)
    for name,data in sorted(payload.items()):
        p = target/name; p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f: f.write(data)
    manifest = {'schema':'qeq-sdk-native-stage-c-package-v1',
        'scope':{'builds':1,'scalar_calls':8,'physical_endpoint':None,'candidate_is_unmodified_sdk':False,
                 'automatic_retry':False,'performance_measurement':False},
        'source_variant':port['manifest']['identity'],'sdk_image_sha256':SDK_IMAGE_SHA,
        'sdk_launchers':{'cslc':'e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3',
                        'cs_python':'62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'},
        'stage_a_sha256':STAGE_A_SHA,'stage_b_sha256':PREPARATION_SHA,'files':inventory(target)}
    write_json(target/'package_manifest.json',manifest)
    verify_package(target)
    load_numerical_inputs(target)
    require(all((HERE/n).read_bytes() == data for n,data in before.items()), 'Stage C source changed during packaging')
    out = HERE/'package-v1.tar.gz'
    with out.open('xb') as stream:
        with tarfile.open(fileobj=stream,mode='w:gz') as tar:
            for name in sorted(inventory(target)):
                data = (target/name).read_bytes(); info = tarfile.TarInfo(name)
                info.size=len(data); info.mode=0o600; info.mtime=0
                tar.addfile(info,io.BytesIO(data))
    report = {'status':'packaged-local-numerical-inputs-revalidated','archive_bytes':out.stat().st_size,
        'archive_sha256':sha(out),'manifest_sha256':sha(target/'package_manifest.json'),
        'file_count':len(manifest['files'])+1,'compiler_executed':False,'runtime_executed':False}
    write_json(HERE/'package-v1.json',report)
    print(json.dumps(report,indent=2))


if __name__ == '__main__': main()
