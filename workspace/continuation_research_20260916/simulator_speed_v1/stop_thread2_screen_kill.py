"""One explicitly approved force-stop of the already TERM-signalled trial.

The user approved continuing after the live/unwritten-output risk was stated.
Keep disk evidence and the VM. Revalidate all three observed process identities;
fail closed if the group differs. This is not an experiment retry.
"""
import importlib.util
import json
from pathlib import Path
import time

HERE = Path(__file__).resolve().parent

def main():
    proof = HERE / 'thread2-operator-stop-v2/result.json'
    prior = json.loads(proof.read_text())
    assert prior['status'] == 'ONE_TERM_SENT_TO_EXACT_OWNED_RUNTIME_GROUP'
    assert prior['signal_count'] == 1 and prior['pid'] == prior['pgid'] == 7165
    assert prior['start_ticks'] == 2455397
    assert time.time() - proof.stat().st_mtime > 20
    spec = importlib.util.spec_from_file_location('reviewed_term', HERE / 'stop_thread2_screen_v2.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    source = module.source
    changes = {
        "out=HERE/'thread2-operator-stop-v2'": "out=HERE/'thread2-operator-kill-v1'",
        'os.killpg(pid,signal.SIGTERM)': 'os.killpg(pid,signal.SIGKILL)',
        'ONE_TERM_SENT_TO_EXACT_OWNED_RUNTIME_GROUP': 'ONE_KILL_SENT_TO_EXACT_OWNED_RUNTIME_GROUP',
        'Stop this owned experiment only; no cleanup, restart or retry':
            'User-approved force-stop of this owned trial after TERM; unwritten output may be lost; keep VM and disk evidence; no cleanup or retry',
    }
    for old, new in changes.items():
        assert source.count(old) == 1, old
        source = source.replace(old, new, 1)
    exec(compile(source, 'explicitly-approved-owned-force-stop', 'exec'),
         dict(__file__=__file__, __name__='__main__'))

if __name__ == '__main__':
    main()
