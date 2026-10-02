"""Bounded deterministic fixture generation; does not run a solver or compiler."""
import hashlib
import json
import math
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "conp_neutrality_feasibility_20261002_v1"

def sha(b): return hashlib.sha256(b).hexdigest()
def bits(x): return struct.pack(">d", x).hex()
def serial(xs):
    s = 0.0
    for x in xs: s += x
    return s
def create(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as f: f.write(data)

def main():
    raw = (OLD / "upstream/src_mod/fix_conp_ME.cpp").read_bytes()
    assert sha(raw) == "9093a36c03e7c034f6b2badf66ca23c89572f12b3e18029f581788f4b258e66d"
    text = raw.decode()
    extracts=[]
    for sig in ["int FixConpGA::reset_nonzero()", "double FixConpGA::POST2ND_localGA_neutrality(double qsum_totalGA, double* q)"]:
        assert text.count(sig)==1
        start=text.index(sig)
        end=text.index("\n}\n", start)+3
        body=text[start:end]
        extracts.append({"signature":sig,"start_line":text[:start].count("\n")+1,
                         "sha256":sha(body.encode()),"text":body})
    create(ROOT/"extracted_functions.inc", "\n".join(x["text"] for x in extracts))
    cases=[]
    def add(name,q,ids,arg,b0,enabled,provenance):
        assert re.fullmatch("[a-z0-9_]+",name)
        cases.append({"name":name,"q":q,"indices":ids,"branch_arg":arg,
                      "b0":b0,"post_enabled":enabled,"weights":[1.0/len(ids)]*len(ids),
                      "provenance":provenance})
    for b0 in [False,True]:
        add("cancel_two_b0_"+str(int(b0)),[.125,-.125],[0,1],0.0,b0,True,"synthetic; no physical model")
    add("cancel_256",[.125,-.125]*128,list(range(256)),0.0,True,True,"synthetic; no physical model")
    add("zeros_four",[0.0,-0.0,0.0,-0.0],list(range(4)),0.0,False,True,"synthetic zero control")
    t=5e-14
    for label,arg in [("below",math.nextafter(t,0.0)),("equal",t),("above",math.nextafter(t,math.inf)),("negative_equal",-t)]:
        add("threshold_"+label,[arg]+[0.0]*255,list(range(256)),arg,True,True,"synthetic boundary; normalized uniform weights")
    add("magnitude_two",[2.0,-2.0]*32,list(range(64)),0.0,False,True,"synthetic challenge to N*epsilon universality")
    receipt=json.loads((OLD/"SOURCES.json").read_text())
    hashes={r["path"]:r["sha256"] for r in receipt["files"]}
    for name,rel,types,enabled in [("2nm_input","examples/2nm_GRA/data.lammpsdata",{3,4},True),
                                    ("nano_input","examples/GRA_nanochannel/data_small.lammpsdata",{1,2},False)]:
        data=(OLD/"upstream"/rel).read_bytes(); assert sha(data)==hashes[rel]
        src=data.decode(); expected=int(re.search(r"(?m)^\s*(\d+) atoms\s*$",src)[1])
        block=src.split("Atoms # full",1)[1]
        rows=[]
        for line in block.splitlines():
            fields=line.split("#",1)[0].split()
            if not fields: continue
            if not fields[0].isdigit(): break
            assert len(fields) in (7,10)
            rows.append((int(fields[0]),int(fields[2]),float(fields[3])))
        assert len(rows)==expected and len({r[0] for r in rows})==expected
        ids=[i for i,r in enumerate(rows) if r[1] in types]
        q=[r[2] for r in rows]
        arg=serial([r[2] for r in rows if r[1] not in types])+serial([r[2] for r in rows if r[1] in types])
        add(name,q,ids,arg,True,enabled,{"source":rel,"sha256":hashes[rel],"actual_solved_endpoint":False,
            "note":"Stored input charges; artificial uniform correction weights and inverse capacitance. Grouped file-order argument is a diagnostic, not a recorded native solver argument."})
    lines=[str(len(cases))]
    for c in cases:
        lines.append(f"{c['name']} {len(c['q'])} {len(c['indices'])} {int(c['b0'])} {int(c['post_enabled'])} {bits(c['branch_arg'])}")
        lines.append(" ".join(bits(q) for q in c["q"]))
        lines.extend(f"{i} {bits(w)}" for i,w in zip(c["indices"],c["weights"]))
    create(ROOT/"fixtures.txt","\n".join(lines)+"\n")
    manifest={"upstream_source_sha256":sha(raw),"extracts":[{k:v for k,v in x.items() if k!="text"} for x in extracts],
              "cases":[{k:v for k,v in c.items() if k not in ("q","indices","weights")} | {"n":len(c["q"]),"electrodes":len(c["indices"])} for c in cases],
              "fixture_sha256":sha((ROOT/"fixtures.txt").read_bytes()),"harness_sha256":sha((ROOT/"harness.cpp").read_bytes()),
              "limits":"No full LAMMPS, native solve, MPI or MD. This does not turn input charges into solver endpoints."}
    create(ROOT/"manifest.json",json.dumps(manifest,indent=2)+"\n")
    print(json.dumps({"cases":len(cases),"source_identity_pass":True,"fixture_bytes":(ROOT/"fixtures.txt").stat().st_size}))

if __name__=="__main__": main()
