import copy
import unittest

import numpy as np

import replay_native as replay
from test_neumaier_oracle import subject_bits, subject_float, subject_step


def subject(values, mode):
    s = c = 0
    for bits in values:
        if mode:
            s, c = subject_step(s, c, bits)
        else:
            s = subject_bits(np.float32(subject_float(s)+subject_float(bits)))
    final = subject_bits(np.float32(subject_float(s)+subject_float(c))) if mode else s
    return s, c, final


def fixture(mode):
    """Hand-defined dense4 matrix; synthetic input only, independent NumPy subject."""
    geo = dict(width=2, height=2, nrows=4, ncols=4, local_out_vec_sz=1, local_vec_sz=1)
    caps = dict(max_local_nnz=4, max_local_nnz_cols=2, max_local_nnz_rows=3)
    a = {}
    for name, size, dtype in [("mat_vals_buf", 4, "f4"), ("mat_rows_buf", 4, "u2"),
                             ("mat_col_loc_buf", 2, "u2"), ("mat_col_len_buf", 2, "u2"),
                             ("mat_col_idx_buf", 2, "u2"), ("y_rows_init_buf", 3, "u2"),
                             ("local_nnz", 1, "u2"), ("local_nnz_cols", 1, "u2"), ("local_nnz_rows", 1, "u2")]:
        a["input_"+name] = np.zeros((2, 2, size), dtype=dtype)
    matrix = np.arange(1, 17, dtype="f4").reshape(4, 4)
    vector = np.arange(1, 5, dtype="f4").view("u4")
    coords = {(i, j): subject_bits(matrix[i, j]) for i in range(4) for j in range(4)}
    raw = {"directional_history": np.full((2,2,15), replay.POISON, dtype="u4"),
           "owner_arrivals": np.full((2,2,4), replay.POISON, dtype="u4"),
           "owner_final_state": np.full((2,2,2), replay.POISON, dtype="u4"),
           "arithmetic_status": np.zeros((2,2,12), dtype="u4"),
           "y_local_buf": np.zeros((2,2,1), dtype="f4")}
    partials = {}
    for y in range(2):
        for x in range(2):
            a["input_mat_vals_buf"][y,x] = matrix[2*y:2*y+2,2*x:2*x+2].T.ravel()
            a["input_mat_rows_buf"][y,x] = [0,1,0,1]
            a["input_mat_col_loc_buf"][y,x] = [0,2]
            a["input_mat_col_len_buf"][y,x] = [2,2]
            a["input_mat_col_idx_buf"][y,x] = [0,1]
            a["input_y_rows_init_buf"][y,x] = [0,1,65535]
            a["input_local_nnz"][y,x] = 4
            a["input_local_nnz_cols"][y,x] = 2
            a["input_local_nnz_rows"][y,x] = 2
            direction = 1 if x == y else 2
            split = y + (direction == 2)
            north_cols = list(range(1,split-1,-1))
            south_cols = list(range(split))
            raw["arithmetic_status"][y,x] = [mode,1,1,len(north_cols)*2,len(south_cols)*2,2,2,1,direction,0,1,0]
            for row in range(2):
                vals = lambda cols: [subject_bits(np.float32(matrix[2*y+row,2*x+c]*subject_float(int(vector[2*x+c])))) for c in cols]
                sn, cn, _ = subject(vals(north_cols), mode)
                ss, cs, _ = subject(vals(south_cols), mode)
                merged = subject([sn,cn,ss,cs],1)[2] if mode else subject_bits(np.float32(subject_float(sn)+subject_float(ss)))
                for field, value in enumerate([sn,cn,ss,cs,merged]):
                    raw["directional_history"][y,x,field*3+row] = value
                partials[y,x,row] = merged
    for y in range(2):
        for x in range(2):
            order = [1,0] if (x+y)%2 else [0,1]
            values = []
            for idx, source in enumerate(order):
                kind = 0 if source == x else (1 if source > x else 2)
                value = partials[y,source,x]
                raw["owner_arrivals"][y,x,2*idx:2*idx+2] = [(kind << 16),value]
                values.append(value)
            s,c,final = subject(values,mode)
            raw["owner_final_state"][y,x] = [s,c]
            raw["y_local_buf"][y,x,0] = subject_float(final)
    return a,vector,raw,geo,caps,coords


class Tests(unittest.TestCase):
    def test_three_owned_rows_finalize_function_count(self):
        # One PE owns three rows. Function-invocation count remains one.
        g = dict(width=1,height=1,nrows=3,ncols=3,local_out_vec_sz=3,local_vec_sz=3)
        c = dict(max_local_nnz=3,max_local_nnz_cols=3,max_local_nnz_rows=3)
        a = {"input_mat_vals_buf":np.ones((1,1,3),dtype="f4"),
             "input_mat_rows_buf":np.arange(3,dtype="u2").reshape(1,1,3),
             "input_mat_col_loc_buf":np.arange(3,dtype="u2").reshape(1,1,3),
             "input_mat_col_len_buf":np.ones((1,1,3),dtype="u2"),
             "input_mat_col_idx_buf":np.arange(3,dtype="u2").reshape(1,1,3),
             "input_y_rows_init_buf":np.arange(3,dtype="u2").reshape(1,1,3)}
        for key in ("local_nnz","local_nnz_cols","local_nnz_rows"):
            a["input_"+key]=np.full((1,1,1),3,dtype="u2")
        vec=np.array([1.,2.,3.],dtype="f4").view("u4")
        raw={"directional_history":np.concatenate([vec,np.zeros(9,dtype="u4"),vec]).reshape(1,1,15),
             "owner_arrivals":np.array([0,int(vec[0]),1,int(vec[1]),2,int(vec[2])],dtype="u4").reshape(1,1,6),
             "owner_final_state":np.concatenate([vec,np.zeros(3,dtype="u4")]).reshape(1,1,6),
             "arithmetic_status":np.array([1,1,1,3,0,3,3,1,1,0,1,0],dtype="u4").reshape(1,1,12),
             "y_local_buf":vec.view("f4").reshape(1,1,3)}
        result=replay.replay_native(a,vec,raw,g,c,1)
        self.assertEqual(result["output_scalars"],3)
        raw["arithmetic_status"][0,0,7]=3
        with self.assertRaisesRegex(ValueError,"status"):
            replay.replay_native(a,vec,raw,g,c,1)

    def test_both_modes_independent_subject_and_exact_coordinate_identity(self):
        for mode in (0,1):
            a,v,raw,g,c,coords = fixture(mode)
            result = replay.replay_native(a,v,raw,g,c,mode,coords)
            self.assertEqual(result["matrix_entries"],16)
            self.assertEqual(result["owner_contributions"],8)
            self.assertEqual(result["max_absolute_error"],0)
            self.assertEqual(raw["y_local_buf"].ravel().tolist(),[30.,70.,110.,150.])
            self.assertEqual(result["normal_or_zero_contract"]["multiplications"],16)

    def test_observed_owner_order_and_recorded_state_are_binding(self):
        a,v,raw,g,c,coords = fixture(1)
        for field, index, value in [("directional_history", (0,0,0),1),
                                     ("owner_arrivals", (0,0,0),3<<16),
                                     ("owner_final_state", (0,0,1),1),
                                     ("arithmetic_status", (0,0,8),2)]:
            changed = copy.deepcopy(raw)
            changed[field][index] = value
            with self.assertRaises(ValueError, msg=field):
                replay.replay_native(a,v,changed,g,c,1,coords)
        changed = copy.deepcopy(raw)
        changed["owner_arrivals"][0,0,2:] = changed["owner_arrivals"][0,0,:2]
        with self.assertRaises(ValueError):
            replay.replay_native(a,v,changed,g,c,1,coords)

    def test_input_coordinate_and_unused_poison_guards(self):
        a,v,raw,g,c,coords = fixture(0)
        changed = copy.deepcopy(a)
        changed["input_mat_vals_buf"][0,0,0] = 42
        with self.assertRaisesRegex(ValueError,"coordinate/value"):
            replay.replay_native(changed,v,raw,g,c,0,coords)
        changed = copy.deepcopy(raw)
        changed["directional_history"][0,0,2] = 0
        with self.assertRaisesRegex(ValueError,"poison"):
            replay.replay_native(a,v,changed,g,c,0,coords)
        changed_v = v.copy()
        changed_v[0] = 1
        with self.assertRaisesRegex(ValueError,"subnormal"):
            replay.replay_native(a,changed_v,raw,g,c,0,coords)


if __name__ == "__main__":
    unittest.main()
