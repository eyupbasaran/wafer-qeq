"""Independent local readback of the actual generated static-matrix source tree."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
INPUT_SHA = '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
RECEIPT_SHA = '158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf'
MATRIX = {
    'mat_vals_buf':(2165,'f4','max_local_nnz'),
    'mat_rows_buf':(2165,'u2','max_local_nnz'),
    'mat_col_idx_buf':(75,'u2','max_local_nnz_cols'),
    'mat_col_loc_buf':(75,'u2','max_local_nnz_cols'),
    'mat_col_len_buf':(75,'u2','max_local_nnz_cols'),
    'y_rows_init_buf':(120,'u2','max_local_nnz_rows'),
    'local_nnz':(1,'u2','1'), 'local_nnz_cols':(1,'u2','1'), 'local_nnz_rows':(1,'u2','1'),
}


def need(ok,message):
    if not ok: raise ValueError(message)


def identity(raw): return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def main(output):
    need(output.resolve().parent == HERE, 'Exclusive child output')
    output.mkdir(exist_ok=False)
    receipt_raw = (BASE/'compile-v3/retrieved/retrieval-manifest.json').read_bytes()
    need(identity(receipt_raw)['sha256'] == RECEIPT_SHA, 'Original compiled source receipt')
    receipt = json.loads(receipt_raw)['files']
    root = BASE/'preloaded_v1/source'
    oldroot = BASE/'source-v1'
    old = {p.relative_to(oldroot).as_posix():p.read_bytes() for p in oldroot.rglob('*') if p.is_file()}
    need(all(identity(raw) == receipt['source/'+n] for n,raw in old.items()), 'All original source identities')
    new = {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
    need(set(new) == set(old)|{'matrix/pe_%04d.csl'%i for i in range(1000)}, 'Closed generated tree')
    need(all(new[n] == raw for n,raw in old.items() if n not in ('kernel.csl','layout.csl')), 'Every untouched original byte')

    kernel = new['kernel.csl'].decode()
    imported = '\nparam initialization_module;\nconst frozen_matrix = @import_module(initialization_module);'
    need(kernel.count(imported) == 1, 'One initializer module import')
    restored = kernel.replace(imported,'',1)
    for name,(_,kind,extent) in MATRIX.items():
        typ = 'f32' if kind=='f4' else 'u16'
        declaration = f'var {name}: [{extent}]{typ} = frozen_matrix.{name};'
        need(restored.count(declaration)==1, 'One initialized backing declaration: '+name)
        restored = restored.replace(declaration,f'var {name} = @zeros([{extent}]{typ});',1)
    need(restored.encode()==old['kernel.csl'], 'No other kernel/arithmetic/control edits')

    oldlayout = old['layout.csl'].decode()
    left = oldlayout.index('    var pcol_id: u16 = 0;')
    right = oldlayout.index('    } // while pcol_id',left)+len('    } // while pcol_id')
    layout = new['layout.csl'].decode()
    need(layout.startswith(oldlayout[:left]) and layout.endswith(oldlayout[right:]), 'Layout outside tile loop unchanged')
    generated = layout[left:len(layout)-len(oldlayout[right:])]
    pattern = r'    \{\n        const pcol_id: u16 = (\d+);\n        const prow_id: u16 = (\d+);\n(.*?)\n    \}'
    blocks = list(re.finditer(pattern,generated,re.S))
    need(len(blocks)==1000 and '\n'.join(m.group() for m in blocks)==generated, 'Exactly 1000 explicit tile blocks')
    original_body = oldlayout[oldlayout.index('            const memcpyParams',left):oldlayout.index('\n\n        } // while prow_id',left)]
    normalized = lambda text: re.sub(r'\s+','',text)
    for owner,block in enumerate(blocks):
        x,y = int(block[1]),int(block[2])
        need((x,y)==(owner%40,owner//40), 'All actual tile coordinates')
        extra = '.initialization_module = "matrix/pe_%04d.csl",'%owner
        body = block[3]
        need(body.count(extra)==1, 'Exact module-to-coordinate binding')
        need(normalized(body.replace(extra,'',1))==normalized(original_body), 'Original tile body unchanged')

    archive = (BASE/'input-v1/arrays.npz').read_bytes()
    need(identity(archive)==dict(bytes=5405060,sha256=INPUT_SHA), 'Exact frozen matrix archive')
    manifest_raw = (BASE/'preloaded_v1/initializer-manifest.json').read_bytes()
    manifest = json.loads(manifest_raw)
    need(set(manifest['sources'])==set(new) and all(identity(v)==manifest['sources'][n] for n,v in new.items()), 'Manifest covers actual source bytes')
    words=total_bytes=0
    with np.load(BASE/'input-v1/arrays.npz',allow_pickle=False) as z:
        arrays = {name:z['input_'+name].copy() for name in MATRIX}
        for owner in range(1000):
            text = new['matrix/pe_%04d.csl'%owner].decode()
            declarations = re.findall(r'const (\w+) = \[(\d+)\](f32|u16)\{(.*?)\};',text,re.S)
            need([d[0] for d in declarations]==list(MATRIX), 'Nine ordered actual declarations')
            total = hashlib.sha256()
            for name,extent,typ,body in declarations:
                wanted_extent,kind,_ = MATRIX[name]
                need(int(extent)==wanted_extent and typ==('f32' if kind=='f4' else 'u16'), 'Actual declared ABI')
                if kind=='f4':
                    tokens = re.findall(r'@bitcast\(f32, @as\(u32, 0x([0-9a-f]{8})\)\)',body)
                    residue = re.sub(r'@bitcast\(f32, @as\(u32, 0x[0-9a-f]{8}\)\)','',body)
                    raw = np.array([int(t,16) for t in tokens],dtype='<u4').tobytes()
                else:
                    tokens = re.findall(r'\d+',body)
                    need(all(0<=int(t)<=65535 for t in tokens), 'All u16 literals representable')
                    residue = re.sub(r'\d+','',body)
                    raw = np.array([int(t) for t in tokens],dtype='<u2').tobytes()
                need(not residue.replace(',','').strip() and len(tokens)==wanted_extent, 'Only exact finite literals')
                wanted = arrays[name][owner//40,owner%40].astype('<'+kind,copy=False).tobytes()
                need(raw==wanted, 'Every actual emitted word matches frozen input')
                need(identity(raw)=={k:manifest['tiles'][owner]['arrays'][name][k] for k in ('bytes','sha256')}, 'Actual per-array manifest digest')
                words+=len(tokens);total_bytes+=len(raw);total.update(raw)
            need(total.hexdigest()==manifest['tiles'][owner]['payload_sha256'], 'Actual whole-tile payload digest')
    need((words,total_bytes)==(4678000,13686000), 'Full readback totals')
    result = dict(status='PASS_INDEPENDENT_PRELOADED_SOURCE_REVIEW',source_files=len(new),
        checked_matrix_words=words,checked_matrix_bytes=total_bytes,
        kernel_numerics_control_unchanged=True,tiles_exactly_coordinate_bound=True,
        tile_instantiation_order_change='Original column-major; generated row-major. Coordinate parameter functions reviewed as pure.',
        initializer_manifest=identity(manifest_raw),producer=identity(Path(__file__).read_bytes()),
        compiler_invoked=False,compiled_initializer_bytes_verified=False,runtime_placement_verified=False)
    with (output/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    main(p.parse_args().output)
