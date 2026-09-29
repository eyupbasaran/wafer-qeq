"""Verify and join already-downloaded release parts. No network or science."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil


def main(folder):
    folder=folder.resolve();manifest=json.loads((folder/'COMPLETE_ARCHIVE_PARTS.json').read_text())
    name=manifest['archive_name']
    if Path(name).name!=name:raise ValueError('Unsafe output name')
    target=folder/name
    if target.exists():raise FileExistsError('Refuse overwrite: '+str(target))
    if shutil.disk_usage(folder).free<manifest['archive_bytes']+1024**3:raise RuntimeError('Insufficient disk space')
    whole=hashlib.sha256()
    # Validate all inputs before creating the output.
    for part in manifest['parts']:
        if Path(part['name']).name!=part['name']:raise ValueError('Unsafe part name')
        p=folder/part['name'];h=hashlib.sha256()
        if p.stat().st_size!=part['bytes']:raise ValueError('Part size mismatch')
        with p.open('rb') as f:
            while b:=f.read(4*1024*1024):h.update(b)
        if h.hexdigest()!=part['sha256']:raise ValueError('Part hash mismatch: '+part['name'])
    with target.open('xb') as dest:
        for part in manifest['parts']:
            with (folder/part['name']).open('rb') as f:
                while b:=f.read(4*1024*1024):whole.update(b);dest.write(b)
    if target.stat().st_size!=manifest['archive_bytes'] or whole.hexdigest()!=manifest['archive_sha256']:
        raise ValueError('Whole archive verification failed; retain for diagnosis, do not use')
    print(json.dumps({'status':'PASS','path':str(target),'sha256':whole.hexdigest(),'scientific_executions':0}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);main(p.parse_args().folder)
