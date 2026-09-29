"""Prepare reduced-readback development tooling without changing compiled code.

This is a distinct capture schema. It cannot satisfy the full pilot audit.
No SSH, compiler, simulator, or modification of previous evidence occurs here.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent

def sha(raw):return hashlib.sha256(raw).hexdigest()

def once(text,before,after):
    if text.count(before)!=1:raise ValueError('Nonunique compact anchor: '+before)
    return text.replace(before,after,1)

def derive():
    raw=(HERE/'pilot_driver_t2.py').read_bytes()
    if sha(raw)!='a366b0216bfb2ccca52c778d4af1751d3ddad60508f1864b363a203567fae84d':
        raise ValueError('Pinned full thread-2 parent')
    s=raw.decode()
    s=once(s,'One resident-pilot SDK session with one terminal seven-symbol readback.',
        'Compact development-only six-symbol capture; never full pilot qualification.')
    s=once(s,"'pilot_scalars': (46, 'u4'), 'pilot_h_trace': (200, 'u4'),",
        "'pilot_scalars': (46, 'u4'),")
    s=once(s,'def from_wire(wire, extent, kind):',
        'def from_wire(wire, extent, kind, width=WIDTH, height=HEIGHT):')
    s=once(s,'wire.shape == (OWNERS * extent,)','wire.shape == (width * height * extent,)')
    s=once(s,'wire.reshape((HEIGHT, WIDTH, extent),','wire.reshape((height, width, extent),')
    s=once(s,'values.reshape((OWNERS, extent),','values.reshape((width * height, extent),')
    s=once(s,"extent, kind = SPEC[name]\n        wire = np.full(OWNERS * extent, WIRE_POISON, dtype='u4')",
        "extent, kind = SPEC[name]\n        x, y, width, height = (49, 29, 1, 1) if name in ('pilot_scalars', 'pilot_time') else (0, 0, WIDTH, HEIGHT)\n        wire = np.full(width * height * extent, WIRE_POISON, dtype='u4')")
    s=once(s,'0, 0, WIDTH, HEIGHT, extent, **params(kind)),',
        'x, y, width, height, extent, **params(kind)),')
    s=once(s,'values = from_wire(wire, extent, kind)',
        'values = from_wire(wire, extent, kind, width, height)')
    s=once(s,"records.append(dict(symbol=name, complete=completed, path='raw/' + path.name,",
        "records.append(dict(symbol=name, complete=completed, region=dict(x=x,y=y,width=width,height=height), path='raw/' + path.name,")
    s=once(s,'len(records) == 7','len(records) == 6')
    if s.count('PASS_TERMINAL_READBACK_ONLY')!=2:raise ValueError('Pass label anchors')
    s=s.replace('PASS_TERMINAL_READBACK_ONLY','PASS_COMPACT_DEVELOPMENT_READBACK_ONLY')
    s=once(s,'result = dict(status=status, primary_error=primary_error, stop_error=stop_error,',
        "result = dict(status=status, capture_schema='development-compact-v1', full_capture_qualification_possible=False,\n                      omitted_full_diagnostics=['pilot_h_trace', 'nonroot_scalars', 'nonroot_clocks'],\n                      primary_error=primary_error, stop_error=stop_error,")
    s=once(s,"owner_order='owner=50*y+x'",
        "owner_order='full rectangles: owner=50*y+x; root-only fields: one row for owner1499'")
    s=once(s,"'One exported start, at most two resident ordinary-H calls per frozen kernel; no full-solve acceptance'",
        "'Development smoke capture only: one start/two H calls, all-owner input/status/q/r/local-sums; root scalars/time; H traces and nonroot scalar/time checks omitted; no full qualification'")
    compile(s,'compact_driver_t2.py','exec')
    return s.encode()

def main():
    raw=derive()
    files={'compact_driver_t2.py':raw}
    for name in files:
        if (HERE/name).exists():raise ValueError('Fresh compact source only')
    for name,raw in files.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    full_words=1500*(4+16+8+24+46+200+171)
    compact_words=1500*(4+16+8+24)+46+171
    result=dict(status='PASS_COMPACT_SOURCE_PREPARED_NOT_EXECUTED',
        compiled_code_changed=False,compiler_invocations=0,network_connections=0,
        full_validation_unchanged=True,compact_is_full_qualification=False,
        full_sdk_wire_words=full_words,compact_sdk_wire_words=compact_words,
        wire_word_reduction_fraction=1-compact_words/full_words,
        host_wall_speedup_measured=False,files={n:dict(bytes=len(v),sha256=sha(v)) for n,v in files.items()})
    with (HERE/'compact-derivation.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
