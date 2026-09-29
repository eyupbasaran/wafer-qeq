"""One distinct v2 operation; same reviewed transport, fresh namespace and captures."""
import argparse
from campaign_support import transport


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['probe','deploy','status','retrieve'])
    args = parser.parse_args()
    operation = transport()
    if args.mode == 'deploy':
        # A successful read-only new-operation probe is required before deployment.
        import json
        probe = json.loads((operation.HERE/'vm-probe-v1.json').read_text())
        operation.require(probe['returncode'] == 0,'No successful v2 VM probe')
        data = json.loads(probe['stdout'])
        operation.require(data['hostname'] == 'ip-172-31-47-234' and data['user'] == 'ubuntu', 'Unexpected VM identity')
        operation.require(data['fresh_namespace_absent'] and not data['matching_processes'], 'VM not ready')
        operation.require(data['free_bytes'] > 4*1024**3,'Insufficient free disk')
        manifest = json.loads((operation.HERE/'package-v1/package_manifest.json').read_text())
        for name,expected in manifest['sdk_launchers'].items():
            operation.require(data['sdk'][name]['sha256'] == expected,'SDK launcher probe differs')
        image = 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
        operation.require(data['sdk'][image]['sha256'] == manifest['sdk_image_sha256'],'SDK image probe differs')
    getattr(operation,args.mode)()
