"""Independent synthetic/source contracts; never calls generate() or a compiler."""
import re
import unittest
from pathlib import Path

import numpy as np
from scipy import sparse
import generate as gen
import geometry as geo
import csl_transform as transform


def synthetic_dense_pack(matrix, width, height, padding=2):
    """Independent tiny CSC packer solely for decoder/emitter regression input."""
    a=np.asarray(matrix,dtype='<f4'); n=a.shape[0]
    rb,cb=n//height,n//width; z=rb*cb
    extents=dict(mat_vals_buf=z+padding,mat_rows_buf=z+padding,
                 mat_col_idx_buf=cb,mat_col_loc_buf=cb,mat_col_len_buf=cb,
                 y_rows_init_buf=rb,local_nnz=1,local_nnz_cols=1,local_nnz_rows=1)
    arrays={name:np.zeros((height,width,extent),dtype='<f4' if name=='mat_vals_buf' else '<u2')
            for name,extent in extents.items()}
    for y in range(height):
        for x in range(width):
            block=a[y*rb:(y+1)*rb,x*cb:(x+1)*cb]
            arrays['mat_vals_buf'][y,x,:z]=block.reshape(z,order='F')
            arrays['mat_rows_buf'][y,x,:z]=np.tile(np.arange(rb),cb)
            arrays['mat_col_idx_buf'][y,x]=np.arange(cb)
            arrays['mat_col_loc_buf'][y,x]=np.arange(cb)*rb
            arrays['mat_col_len_buf'][y,x]=rb
            arrays['y_rows_init_buf'][y,x]=np.arange(rb)
            arrays['local_nnz'][y,x,0]=z
            arrays['local_nnz_cols'][y,x,0]=cb
            arrays['local_nnz_rows'][y,x,0]=rb
    return arrays


class GenerationContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selector=gen.helper('continuation_research_20260914/resident_pcg_v1/memory_probe_v1/selection.py',
            '3525b4794f1d80591e206d2e0287b4959b0d7842bc9788cb072328372071ac4a','review_grid_selection')
        cls.decoder=gen.helper('continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/generate.py',
            '6ddd7aec9a9adf086dbe1c6f027cd3f43be7624d0dccc32a365db2f86dd64e48','review_grid_decoder')
        cls.parent=(gen.BASE/'source/layout.csl').read_bytes()
        cls.original=np.arange(1,37,dtype='<f4').reshape(6,6)
        cls.p=np.asarray([4,0,5,2,1,3],dtype=np.int64)

    def synthetic(self):
        return synthetic_dense_pack(self.original[self.p,:][:,self.p],3,2)

    def test_source_pins_current(self):
        self.assertEqual(gen.ident((gen.BASE/'manifest.json').read_bytes())['sha256'],gen.BASE_SHA)
        self.assertEqual(gen.ident(gen.PERM.read_bytes())['sha256'],gen.PERM_SHA)
        for name,pin in gen.PINS.items():
            self.assertEqual(gen.ident((gen.FROZEN/name).read_bytes())['sha256'],pin)

    def test_synthetic_original_coordinates_and_padding(self):
        result=self.decoder.original_coordinate_check(self.synthetic(),self.p,sparse.csr_matrix(self.original),3,2)
        self.assertEqual(result['recovered_entries'],36)
        self.assertTrue(result['coefficient_bits_exact'])
        self.assertTrue(result['all_inactive_padding_bits_zero'])

    def test_independent_decode_rejects_coefficient_and_padding_corruption(self):
        for mutation in ('coefficient','padding','column'):
            arrays=self.synthetic()
            if mutation=='coefficient': arrays['mat_vals_buf'][0,0,0]+=1
            elif mutation=='padding': arrays['mat_rows_buf'][0,0,-1]=1
            else: arrays['mat_col_idx_buf'][0,0]=[1,0]
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                self.decoder.original_coordinate_check(arrays,self.p,sparse.csr_matrix(self.original),3,2)

    def test_matrix_text_uses_fp32_bits_and_exact_owner_coordinate(self):
        arrays=self.synthetic()
        for owner in range(6):
            raw,specs,payload=gen.matrix_module(arrays,owner,3)
            self.assertIn(f'owner {owner} at ({owner%3},{owner//3})'.encode(),raw)
            self.assertEqual(list(specs),list(gen.MATRIX_NAMES))
            self.assertEqual(specs['mat_vals_buf']['extent'],8)
            self.assertEqual(specs['mat_vals_buf']['dtype'],'f4')
            self.assertEqual(len(payload),64)
        arrays['mat_vals_buf'][0,0,0]=np.asarray([0x80000000],dtype='<u4').view('<f4')[0]
        raw,_,_=gen.matrix_module(arrays,0,3)
        self.assertIn(b'0x80000000',raw)

    def test_matrix_text_rejects_wrong_integer_dtype(self):
        arrays=self.synthetic();arrays['mat_rows_buf']=arrays['mat_rows_buf'].astype('u4')
        with self.assertRaises(ValueError):gen.matrix_module(arrays,0,3)

    def test_layout_coordinates_modules_and_selected_set(self):
        g=geo.geometry(50,30);selected=[0,49,51,775,1450,1499]
        raw=gen.render_layout(self.parent,g,self.selector,selected);text=raw.decode()
        pattern=(r'const pcol_id: u16 = (\d+);\s*const prow_id: u16 = (\d+);.*?'
                 r'\.initialization_module = "matrix/pe_(\d+)\.csl".*?'
                 r'@set_tile_code\(pcol_id, prow_id, "(kernel|stub)\.csl", params\);')
        blocks=re.findall(pattern,text,re.S)
        self.assertEqual(len(blocks),1500)
        full=[]
        for owner,(x,y,module,kernel) in enumerate(blocks):
            self.assertEqual((int(x),int(y),int(module)),(owner%50,owner//50,owner))
            if kernel=='kernel':full.append(owner)
        self.assertEqual(full,selected)
        self.assertIn('@comptime_assert(prows == 30 and pcols == 50)',text)
        self.assertNotIn('@comptime_assert(prows == 25 and pcols == 40)',text)
        exports=lambda s:re.findall(r'@export_name\([^\n]+',s)
        self.assertEqual(exports(text),exports(self.parent.decode()))
        self.assertEqual(text.count('.reduceParams = reduce.get_params'),1500)
        self.assertEqual(text.count('.ownership = owners.get_params'),1500)

    def test_full_layout_has_zero_stubs(self):
        text=gen.render_layout(self.parent,geo.geometry(50,30),self.selector,None).decode()
        self.assertNotIn('"stub.csl"',text)
        self.assertEqual(text.count('"kernel.csl"'),1500)

    def test_selected_layout_stub_exports_match_new_kernel(self):
        g=geo.geometry(50,30);s=geo.schedule(g)
        kernel=(gen.BASE/'source/kernel.csl').read_bytes()
        native=(gen.BASE/'source/hypersparse_spmv/pe.csl').read_bytes()
        changed=transform.transform_sources(kernel,native,width=50,height=30,local_size=2,
                    max_local_nnz=953,phase_counts=tuple(s['phase_counts']))
        layout=gen.render_layout(self.parent,g,self.selector,[0,1499])
        stub,proof=self.selector.make_stub(layout,changed['kernel'])
        self.assertTrue(proof['scientific_execution_forbidden'])
        self.assertFalse(proof['imports_matrix_spmv_or_allreduce'])
        self.assertIn(b'NEVER RUN',stub)
        for field in ('pilot_input_bits','pilot_status','pilot_vectors','pilot_sums',
                      'pilot_scalars','pilot_h_trace','pilot_time'):
            self.assertTrue(any(e['name']==field for e in proof['exports']))

    def test_chi_b_owner_packing_inverse_and_sdk_column_major_wire(self):
        for width,height in ((50,30),(100,30)):
            g=geo.geometry(width,height);L=g['local_size'];count=g['owners']
            permutation=np.roll(np.arange(3000),113);inverse=np.argsort(permutation)
            vectors=[np.arange(3000,dtype='<u4')+10000,np.arange(3000,dtype='<u4')+20000]
            packed=np.empty((height,width,2*L),dtype='<u4')
            for i,v in enumerate(vectors):packed[:,:,i*L:(i+1)*L]=v[permutation].reshape(height,width,L)
            wire=packed.flatten(order='F')
            for owner in (0,1,1024,count-1):
                y,x=divmod(owner,width)
                for i,v in enumerate(vectors):
                    for lane in range(L):
                        expected=v[permutation[owner*L+lane]]
                        self.assertEqual(wire[y+height*(x+width*(i*L+lane))],expected)
                source=height*x+y
                for lane in range(L):
                    self.assertEqual(source*L+lane,g['column_band']*x+L*y+lane)
            for i,v in enumerate(vectors):
                np.testing.assert_array_equal(packed[:,:,i*L:(i+1)*L].reshape(3000)[inverse],v)

    def test_protocol_geometry_matches_transform_schema(self):
        parent=(gen.BASE/'source/protocol.csl').read_bytes()
        for width,height,L in ((50,30,2),(100,30,1)):
            g=geo.geometry(width,height);text=geo.render_protocol(parent,g).decode()
            self.assertIn(f'const OWNER_COUNT: u32 = {width*height};',text)
            self.assertIn(f'const CHUNK_WORDS: u16 = {L};',text)
            self.assertIn(f'const PERMUTATION_WORDS: u16 = {L+1};',text)
            self.assertIn(f'(kind << {g["owner_bits"]})',text)
            self.assertIn(f'kind < {1<<g["kind_bits"]}',text)
            self.assertNotIn('Owner1000..1023',text)
            self.assertNotEqual(geo.tag(g,1,3,0),geo.tag(g,1,3,1024))


if __name__=='__main__': unittest.main()
