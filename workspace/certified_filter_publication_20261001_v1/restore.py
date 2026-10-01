"""Verify and safely restore the lossless archive to a NEW directory only."""
import argparse,hashlib,json,zipfile
from pathlib import Path,PurePosixPath
def main():
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('destination',type=Path);a=p.parse_args()
    assert not a.destination.exists(),'Fresh destination required; never overwrite existing evidence'
    with zipfile.ZipFile(a.archive) as z:
        m=json.loads(z.read('MANIFEST.json'));assert m['schema']=='qeq-lossless-content-addressed-archive-v1'
        names={};root=a.destination.resolve()
        for name,pin in m['files'].items():
            pp=PurePosixPath(name);assert not pp.is_absolute() and '..' not in pp.parts and ':' not in name and '\\' not in name
            target=(root/Path(*pp.parts)).resolve();assert target.is_relative_to(root)
            folded=str(target).casefold();assert folded not in names,'Case-insensitive pathname collision';names[folded]=target
        # Verify every unique blob before creating any output tree.
        for h in {v['sha256'] for v in m['files'].values()}:
            d=hashlib.sha256()
            with z.open('blobs/'+h) as f:
                for block in iter(lambda:f.read(1024**2),b''):d.update(block)
            assert d.hexdigest()==h
        root.mkdir()
        for name,pin in m['files'].items():
            target=root/Path(*PurePosixPath(name).parts);target.parent.mkdir(parents=True,exist_ok=True);count=0
            with target.open('xb') as dst,z.open('blobs/'+pin['sha256']) as src:
                for block in iter(lambda:src.read(1024**2),b''):dst.write(block);count+=len(block)
            assert count==pin['bytes']
        with (root/'MANIFEST.json').open('xb') as f:f.write(z.read('MANIFEST.json'))
    print('RESTORED_LOSSLESS',len(m['files']),str(root))
if __name__=='__main__':main()
