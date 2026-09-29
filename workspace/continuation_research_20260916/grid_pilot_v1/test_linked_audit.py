"""Synthetic selected-static ABI tests; no compiler, runtime or actual ELF audit."""
import copy
import hashlib
import importlib.util
from pathlib import Path
import unittest

import numpy as np

SPEC=importlib.util.spec_from_file_location('grid_linked_audit',Path(__file__).with_name('linked_audit.py'))
M=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(M)


def symbols(clock=True):
    out=[]; address=1000
    for name,size in dict(M.BACKINGS, pilot_phase=2,pilot_armed=2,pilot_divs=2,pilot_roots=2).items():
        if name == 'pilot_clock' and not clock: continue
        out.append(dict(name=name,type=1,address=address,bytes=size,section_index=1,
                        section='.bss',section_flags=3,section_type=8))
        address += size
    return out


class LinkedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.legacy,*_=M.helpers(M.matrix_spec(M.PARAMS))

    def test_exact_17_revised_backings(self):
        self.assertEqual(len(M.BACKINGS),17)
        self.assertEqual(sum(M.BACKINGS.values()),1656)
        self.assertEqual(M.BACKINGS['pilot_vectors'],32)
        self.assertEqual(M.BACKINGS['pilot_h_trace'],800)

    def test_root_requires_clock(self):
        with self.assertRaisesRegex(ValueError,'missing pilot_clock'):
            M.named_for_owner(self.legacy,[],symbols(False),1499,[0,1499])

    def test_nonroot_missing_clock_is_only_exception(self):
        row=M.named_for_owner(self.legacy,[],symbols(False),0,[0,1499])
        self.assertFalse(row['emitted_clock'])
        self.assertEqual(len(row['backings']),16)
        self.assertEqual(len(row['optional_state']),4)

    def test_missing_control_state_rejected(self):
        rows=[s for s in symbols() if s['name']!='pilot_armed']
        with self.assertRaisesRegex(ValueError,'four control'):
            M.named_for_owner(self.legacy,[],rows,0,[0,1499])

    def test_split_pilot_v_is_not_silently_accepted(self):
        rows=[s for s in symbols() if s['name']!='pilot_v']
        rows.append(dict(name='pilot_v_0',type=1,address=4000,bytes=4,section_index=1,
                         section='.bss',section_flags=3,section_type=8))
        with self.assertRaisesRegex(ValueError,'missing pilot_v'):
            M.named_for_owner(self.legacy,[],rows,0,[0,1499])

    def test_wrong_export_size_rejected(self):
        rows=symbols(); rows[2]['bytes']=48
        with self.assertRaisesRegex(ValueError,'exact pilot backing size'):
            M.named_for_owner(self.legacy,[],rows,0,[0,1499])

    def test_missing_and_duplicate_owners_rejected(self):
        row=dict(owner=0,static_end=48000,static_headroom=1152,reserve_pass=True)
        for images in ([row],[row,dict(row)]):
            with self.assertRaisesRegex(ValueError,'distinct selected'):
                M.summarize(images,[0,1499],1500,1498)

    def test_reserve_failure_is_not_promoted(self):
        rows=[dict(owner=0,static_end=48128,static_headroom=1024,reserve_pass=True),
              dict(owner=1499,static_end=48129,static_headroom=1023,reserve_pass=False)]
        result=M.summarize(rows,[0,1499],1500,1498)
        self.assertTrue(result['status'].startswith('FAIL_'))
        self.assertFalse(result['full_grid_fit_proven'])

    def test_owner_bound_by_full_payload_not_name(self):
        tile=dict(owner=1499,x=49,y=29,arrays={'a':dict(bytes=4,sha256='exact')})
        init=dict(payload_sha256='payload',objects={'a':dict(bytes=4,sha256='exact')})
        self.assertEqual(M.bind_owner(init,{'payload':tile},[0,1499])['owner'],1499)
        bad=copy.deepcopy(init);bad['objects']['a']['sha256']='bad'
        with self.assertRaisesRegex(ValueError,'initializer bits'):
            M.bind_owner(bad,{'payload':tile},[0,1499])

    def test_all_archive_tiles_match_exact_bits_and_padding(self):
        params=dict(max_local_nnz=3,max_local_nnz_cols=2,max_local_nnz_rows=2)
        spec=M.matrix_spec(params)
        arrays={name:np.arange(1,1+4*extent,dtype='<'+kind).reshape(2,2,extent)
                for name,(extent,kind) in spec.items()}
        tiles=[]
        for owner in range(4):
            y,x=divmod(owner,2); pins={};combined=hashlib.sha256()
            for name,(extent,kind) in spec.items():
                raw=arrays[name][y,x].tobytes();combined.update(raw)
                pins[name]=dict(extent=extent,dtype=kind,**M.ident(raw),all_zero=not any(raw))
            tiles.append(dict(owner=owner,x=x,y=y,module=f'matrix/pe_{owner:04d}.csl',
                              arrays=pins,payload_sha256=combined.hexdigest()))
        manifest=dict(geometry=dict(width=2,height=2,owners=4),params=params,
                      matrix_symbol_order=list(spec),tiles=tiles)
        self.assertEqual(len(M.bind_tiles(manifest,arrays)),4)
        arrays['mat_vals_buf'][1,1,-1]+=np.float32(1)
        with self.assertRaisesRegex(ValueError,'archive array/padding'):
            M.bind_tiles(manifest,arrays)


if __name__=='__main__':unittest.main(verbosity=2)
