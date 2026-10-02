"""Portable read/verify/restore. Never overwrites files or executes evidence."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath
import shutil
import zipfile
def main():
    ap=argparse.ArgumentParser();ap.add_argument('archive',type=Path);ap.add_argument('--destination',type=Path);args=ap.parse_args()
    with zipfile.ZipFile(args.archive) as z:
        manifest=json.loads(z.read('MANIFEST.json'));assert manifest['schema']==1
        hashes={r['sha256']:r['bytes'] for r in manifest['files']}
        for digest,size in hashes.items():
            h=hashlib.sha256();n=0
            with z.open('blobs/'+digest) as src:
                while b:=src.read(1024*1024):h.update(b);n+=len(b)
            assert h.hexdigest()==digest and n==size
        if args.destination:
            root=args.destination.resolve();root.mkdir(parents=True,exist_ok=False)
            for r in manifest['files']:
                rel=PurePosixPath(r['path']);assert not rel.is_absolute() and '..' not in rel.parts and '\\' not in r['path']
                target=root.joinpath(*rel.parts).resolve();assert target.is_relative_to(root)
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open('blobs/'+r['sha256']) as src,target.open('xb') as dst:shutil.copyfileobj(src,dst)
        print(json.dumps({'logical_files':len(manifest['files']),'unique_blobs_verified':len(hashes),'restored':bool(args.destination),'destination':str(args.destination) if args.destination else None}))
if __name__=='__main__':main()
