"""Small safe-destination tests; not another full archive restore."""
from pathlib import Path
import json
from apply_supplement import apply,HERE,NAME
def main():
    out=HERE/'supplement-tests-v1';out.mkdir();manifest=(HERE/'restored/MANIFEST.json').read_bytes();rows=[]
    fresh=out/'fresh';fresh.mkdir()
    with (fresh/'MANIFEST.json').open('xb') as f:f.write(manifest)
    result=apply(fresh);assert result['sha256']=='e7deae520d7b85a51ab6051af0a3ebfa58f5ff8b5c3edb0af3082bf18133d630';rows.append('matching_manifest_adds_exact_fixture')
    before=(fresh/NAME).read_bytes()
    try:apply(fresh)
    except AssertionError:rows.append('existing_destination_refused')
    else:raise AssertionError('Overwrite accepted')
    assert (fresh/NAME).read_bytes()==before
    wrong=out/'wrong';wrong.mkdir()
    with (wrong/'MANIFEST.json').open('x') as f:f.write('{}')
    try:apply(wrong)
    except AssertionError:rows.append('different_manifest_refused')
    else:raise AssertionError('Wrong manifest accepted')
    assert not (wrong/'workspace').exists()
    with (HERE/'SUPPLEMENT_TESTS.json').open('x') as f:json.dump(dict(status='PASS_THREE_SUPPLEMENT_TESTS',checks=rows,scope='Small fixtures, not another full restoration or numerical run'),f,indent=2)
    print('PASS_THREE_SUPPLEMENT_TESTS')
if __name__=='__main__':main()
