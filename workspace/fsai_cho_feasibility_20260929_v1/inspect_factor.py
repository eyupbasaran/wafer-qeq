"""Root-owned single-process entry to the reviewed read-only topology inspector."""
from common import HERE,sha,need,load_module

if __name__=='__main__':
    path=HERE/'native_feasibility/inspect_saved_factor.py'
    need(sha(path)=='dd297d0023f188ec390a925a29fe764f6b203f9ce4ffc9656e1c64cb92f67a0d','Reviewed inspector identity')
    load_module('e2_saved_factor_inspector',path).main()
