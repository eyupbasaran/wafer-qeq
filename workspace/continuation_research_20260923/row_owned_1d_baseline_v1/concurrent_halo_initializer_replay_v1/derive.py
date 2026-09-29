"""Correct one ELF format assumption, preserving the failed original inspection."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'concurrent_halo_compile_v2/elf_metadata.py'
PARENT_SHA='81e31a2d4974a102cc5317bbfc0a471d755b8df8d663e40cc3849076fa7ec5d4'
OLD='''                covers = [p for p in loads if p[0] == 1 and p[3]+p[5] <= address and address+size <= p[3]+p[6]]
                need(covers, 'NOBITS fully inside PT_LOAD zero-fill tail')
                # Reject any overlapping file-backed load, even if another segment offers zeros.
                need(not any(p[0] == 1 and max(address, p[3]) < min(address+size, p[3]+p[5]) for p in loads),
                     'No conflicting file-backed payload over NOBITS')
                raw = bytes(size); pos = None; origin = 'NOBITS_PT_LOAD_zero_fill'
'''
NEW='''                file_covers = [p for p in loads if p[0] == 1 and p[3] <= address and address+size <= p[3]+p[5]]
                if file_covers:
                    # NOBITS section bytes need not exist, but a complete PT_LOAD file image can explicitly supply them.
                    positions = [p[2]+address-p[3] for p in file_covers]
                    views = [data[q:q+size] for q in positions]
                    need(all(len(v) == size and v == views[0] for v in views), 'Unambiguous NOBITS file-backed payload')
                    raw = views[0]; pos = positions[0]; origin = 'NOBITS_explicit_PT_LOAD_file_bytes'
                    need(raw == bytes(size), 'Actual NOBITS load bytes are zero, never synthesized')
                    for p in loads:
                        if p[0] != 1: continue
                        lo = max(address, p[3]); hi = min(address+size, p[3]+p[5])
                        if lo < hi:
                            need(data[p[2]+lo-p[3]:p[2]+hi-p[3]] == raw[lo-address:hi-address], 'No conflicting overlapping NOBITS file payload')
                else:
                    covers = [p for p in loads if p[0] == 1 and p[3]+p[5] <= address and address+size <= p[3]+p[6]]
                    need(covers, 'NOBITS fully inside PT_LOAD zero-fill tail')
                    need(not any(p[0] == 1 and max(address, p[3]) < min(address+size, p[3]+p[5]) for p in loads),
                         'No conflicting file-backed payload over NOBITS')
                    raw = bytes(size); pos = None; origin = 'NOBITS_PT_LOAD_zero_fill'
'''
def source():
    old=PARENT.read_bytes();assert hashlib.sha256(old).hexdigest()==PARENT_SHA
    s=old.decode();assert s.count(OLD)==1;new=s.replace(OLD,NEW)
    assert new.replace(NEW,OLD)==s
    compile(new,'corrected-elf-inspector','exec');return old,new.encode()
def main():
    old,new=source()
    with (HERE/'elf_metadata.py').open('xb') as f:f.write(new)
    with (HERE/'changes.diff').open('x') as f:f.write(''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='original-failed-checker',tofile='additive-corrected-checker')))
    print(json.dumps(dict(status='PASS_LOCAL_INSPECTOR_DERIVATION_ONLY',sha256=hashlib.sha256(new).hexdigest())))
if __name__=='__main__':main()
