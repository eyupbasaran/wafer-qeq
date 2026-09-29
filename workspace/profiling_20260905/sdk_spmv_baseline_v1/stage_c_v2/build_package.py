"""Freeze one v2 candidate; reuse exact v1 controller, inputs and numeric policy."""
import io
import json
from pathlib import Path
import sys
import tarfile

sys.dont_write_bytecode = True
from campaign_support import HERE, PARENT, PARENT_SHA, common, parent_bytes, parent_manifest
from port_output_queues import generate_port

RUNTIME = ('common.py','sdk_adapter.py','runtime_cli.py','run_campaign.py','memory_inspection.py')
REVISION = ('campaign_support.py','remote_ops.py','build_package.py','port_output_queues.py',
            'test_port_output_queues.py','test_analysis.py','test_campaign_support.py','PORT_REVIEW.md')


def main():
    target = HERE/'package-v1'; archive = HERE/'package-v1.tar.gz'
    common.require(not target.exists() and not archive.exists(),'v2 package already exists')
    parent = parent_manifest()
    common.verify_package(PARENT,PARENT_SHA)
    before = {name:(HERE/name).read_bytes() for name in REVISION}
    port = generate_port()
    payload = {name:parent_bytes(name) for name in RUNTIME}
    for name in parent['files']:
        if name.startswith(('stage_a/','preparation/')): payload[name] = parent_bytes(name)
    for name,data in port['sources'].items():payload['source/'+name] = data
    payload['port-manifest.json'] = (json.dumps(port['manifest'],indent=2,sort_keys=True)+'\n').encode()
    payload['provenance/v1-package-manifest.json'] = (PARENT/'package_manifest.json').read_bytes()
    payload['provenance/v1-port-manifest.json'] = parent_bytes('port-manifest.json')
    for name,data in before.items():payload['revision/'+name] = data
    target.mkdir(exist_ok=False)
    for name,data in sorted(payload.items()):
        path = target/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream:stream.write(data)
    manifest = {key:parent[key] for key in ('schema','scope','sdk_image_sha256','sdk_launchers','stage_a_sha256','stage_b_sha256')}
    manifest.update(source_variant=port['manifest']['identity'],revision='stage-c-v2',
        predecessor_manifest_sha256=PARENT_SHA,
        unchanged_runtime_files={name:parent['files'][name] for name in RUNTIME},files=common.inventory(target))
    common.write_json(target/'package_manifest.json',manifest)
    common.verify_package(target)
    common.load_numerical_inputs(target)
    common.require(all((HERE/name).read_bytes() == data for name,data in before.items()),'Revision changed while packaging')
    with archive.open('xb') as stream:
        with tarfile.open(fileobj=stream,mode='w:gz') as tar:
            for name in sorted(common.inventory(target)):
                data = (target/name).read_bytes();info = tarfile.TarInfo(name)
                info.size=len(data);info.mode=0o600;info.mtime=0
                tar.addfile(info,io.BytesIO(data))
    report = {'status':'packaged-local-numerical-inputs-revalidated','revision':'stage-c-v2',
        'archive_bytes':archive.stat().st_size,'archive_sha256':common.sha(archive),
        'manifest_sha256':common.sha(target/'package_manifest.json'),'file_count':len(manifest['files'])+1,
        'compiler_executed':False,'runtime_executed':False}
    common.write_json(HERE/'package-v1.json',report)
    print(json.dumps(report,indent=2))


if __name__ == '__main__': main()
