"""Prepare a fresh clock-only full-grid tree; never mutate its parent."""
import argparse
import json
from pathlib import Path
import contract as c

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'grid_pilot_v1/full-candidate-50x30-v1'


def prepare(output):
    c.need(output.resolve().parent == HERE and not output.exists(), 'Fresh clock-fix child only')
    files = c.tree(PARENT)
    raw = files.pop('manifest.json')
    producers = {n: c.read(HERE / n) for n in ('prepare.py', 'contract.py')}
    revised, revised_raw = c.transform(files, raw, producers)
    proof = c.validate(revised, revised_raw, raw, files['source/kernel.csl'],
                       files['source/source-manifest.json'], producers)
    output.mkdir(exist_ok=False)
    for name, data in dict(revised, **{'manifest.json': revised_raw}).items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(data)
    c.need(c.tree(PARENT) == dict(files, **{'manifest.json': raw}), 'Parent remains unchanged')
    c.need(c.tree(output) == dict(revised, **{'manifest.json': revised_raw}), 'Written candidate reverified')
    print(json.dumps(proof, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=HERE / 'candidate-full-v1')
    a = p.parse_args()
    prepare(a.output)
