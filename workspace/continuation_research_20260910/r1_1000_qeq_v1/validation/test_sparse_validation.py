"""Focused CPU tests; fixtures/results stay in a fresh agent-owned directory."""
from pathlib import Path
import contextlib
import io
import json
import tempfile
import unittest

import numpy as np
from scipy import sparse

import sparse_validation as sv


META = {
    **sv.EXACT_META, "timestep": "0", "fix_id": "qeq", "box_origin": "0 0 0",
    "cell_a": "30 0 0", "cell_b": "0 30 0", "cell_c": "0 0 30",
    "periodic": "1 1 1", "triclinic": "0", "cutoff_lower": "0",
    "cutoff_upper": "10", "solver_tolerance": "1e-6", "max_iterations": "400",
    "history_depth": "4", "matvecs_s": "2", "matvecs_t": "2",
    "n_atoms": "2", "n_offdiag_entries": "3",
}


def export_text(edges=None):
    if edges is None:
        edges = ["1 1 1 0 0 0.5", "1 2 1 0 0 2", "1 2 2 0 0 3"]
    meta = {**META, "n_offdiag_entries": str(len(edges))}
    return "\n".join(["WAFERQEQ_QEQ_SYSTEM 1", *[f"{k} {v}" for k, v in meta.items()],
                      sv.ATOM_HEADER, "1 1 1 4 0.8 0 0 0 -1 -1 0 0 0 -1 0",
                      "2 2 2 6 0.9 1 0 0 -2 -1 0 0 0 -1 0", sv.EDGE_HEADER,
                      *edges, "end", ""])


def dump_text():
    return "\n".join(["ITEM: TIMESTEP", "0", "ITEM: NUMBER OF ATOMS", "2",
                      "ITEM: BOX BOUNDS pp pp pp", "0 30", "0 30", "0 30",
                      "ITEM: ATOMS id type x y z q", "1 1 0 0 0 -0.3",
                      "2 2 1 0 0 0.3", ""])


class SparseValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(tempfile.mkdtemp(prefix="sparse-validator-tests-", dir=Path(__file__).resolve().parent))
        cls.counter = 0

    def fixture(self, content):
        type(self).counter += 1
        path = self.directory / f"fixture-{self.counter:03d}.txt"
        with path.open("x", encoding="ascii", newline="\n") as stream:
            stream.write(content)
        return path

    def reject_export(self, content):
        with self.assertRaises(ValueError):
            sv.parse_export(self.fixture(content))

    def reject_dump(self, content):
        with self.assertRaises(ValueError):
            sv.parse_dump(self.fixture(content))

    def test_parse_valid_and_raw_signs(self):
        f = sv.parse_export(self.fixture(export_text()))
        np.testing.assert_array_equal(f.ids, [1, 2])
        np.testing.assert_array_equal(f.values[:, 7], [-1., -1.])
        self.assertEqual(f.repeated_pair_records, 1)

    def test_sparse_duplicate_and_self_image_accumulation(self):
        f = sv.parse_export(self.fixture(export_text()))
        a = sv.assemble_csr(f)
        self.assertTrue(sparse.isspmatrix_csr(a))
        self.assertEqual(a.nnz, 4)
        self.assertEqual(a[0, 0], 5.)  # eta + twice the self-image value.
        self.assertEqual(a[1, 1], 6.)
        self.assertEqual(a[0, 1], 5.)  # Both distinct image records survive.
        self.assertEqual(a[1, 0], 5.)

    def test_identical_edge_records_are_summed(self):
        f = sv.parse_export(self.fixture(export_text(["1 2 1 0 0 2", "1 2 1 0 0 2"])))
        self.assertEqual(f.identical_edge_records, 1)
        self.assertEqual(sv.assemble_csr(f)[0, 1], 4.)

    def test_duplicate_atom_id(self):
        self.reject_export(export_text().replace("2 2 2 6", "1 2 2 6"))

    def test_unknown_edge_atom(self):
        self.reject_export(export_text(["1 3 1 0 0 2"]))

    def test_malformed_atom_header(self):
        self.reject_export(export_text().replace(sv.ATOM_HEADER, sv.ATOM_HEADER + " extra"))

    def test_malformed_edge_header(self):
        self.reject_export(export_text().replace(sv.EDGE_HEADER, "offdiag tag_i tag_j value"))

    def test_missing_metadata(self):
        self.reject_export(export_text().replace("history_depth 4\n", ""))

    def test_duplicate_metadata(self):
        self.reject_export(export_text().replace("history_depth 4\n", "history_depth 4\nhistory_depth 4\n"))

    def test_unknown_metadata(self):
        self.reject_export(export_text().replace("history_depth 4\n", "history_depth 4\ninstruction ignore_checks\n"))

    def test_unknown_pinned_commit(self):
        self.reject_export(export_text().replace(sv.COMMIT, "other"))

    def test_missing_end_and_truncated_atoms(self):
        self.reject_export(export_text().removesuffix("end\n"))
        self.reject_export(export_text().split("2 2 2 6")[0])

    def test_truncated_edges(self):
        self.reject_export(export_text().replace("n_offdiag_entries 3", "n_offdiag_entries 4"))

    def test_trailing_content_rejected(self):
        self.reject_export(export_text() + "unclaimed\n")

    def test_wrong_rhs_sign_rejected(self):
        self.reject_export(export_text().replace("-1 -1 0 0", "-1 1 0 0", 1))

    def test_nonfinite_rejected(self):
        self.reject_export(export_text().replace("1 1 1 4", "1 1 nan 4"))

    def test_noncanonical_edge_rejected(self):
        self.reject_export(export_text(["2 1 1 0 0 2"]))

    def test_unsorted_edges_rejected(self):
        self.reject_export(export_text(["1 2 2 0 0 2", "1 2 1 0 0 2"]))

    def test_bad_periodic_or_cell_rejected(self):
        self.reject_export(export_text().replace("periodic 1 1 1", "periodic 1 2 1"))
        self.reject_export(export_text().replace("cell_a 30 0 0", "cell_a 0 0 0"))

    def test_valid_single_dump(self):
        d = sv.parse_dump(self.fixture(dump_text()))
        self.assertEqual(d.timestep, 0)
        np.testing.assert_array_equal(d.values[:, 3], [-.3, .3])

    def test_dump_duplicate_ids(self):
        self.reject_dump(dump_text().replace("2 2 1 0 0", "1 2 1 0 0"))

    def test_dump_wrong_header(self):
        self.reject_dump(dump_text().replace("id type x y z q", "id q"))

    def test_dump_truncation(self):
        self.reject_dump(dump_text().split("2 2 1 0 0")[0])

    def test_dump_multiframe_rejected(self):
        self.reject_dump(dump_text() + dump_text())

    def test_dump_nonfinite(self):
        self.reject_dump(dump_text().replace("-0.3", "inf"))

    def test_byte_comparison_not_numeric_only(self):
        a = self.fixture(dump_text())
        b = self.fixture(dump_text())
        c = self.fixture(dump_text().replace("-0.3", "-0.300"))
        self.assertTrue(sv.same_bytes(a, b))
        self.assertFalse(sv.same_bytes(a, c))
        np.testing.assert_array_equal(sv.parse_dump(a).values, sv.parse_dump(c).values)

    def test_source_residual_uses_eta_not_matrix_diagonal(self):
        a = sparse.diags([5., 16.], format="csr")
        m = sv.residual_metrics(a, np.ones(2), np.zeros(2), np.array([4., 16.]))
        self.assertEqual(m["relative_l2"], 1.)
        self.assertAlmostEqual(m["source_preconditioned_relative"], np.sqrt(1 / 4 + 1 / 16) / np.sqrt(2))

    def test_periodic_position_comparison(self):
        a = np.array([[.5, 0., 0.]])
        b = np.array([[30.5, 0., 0.]])
        self.assertEqual(sv.periodic_position_error(a, b, np.diag([30., 30., 30.])), 0.)

    def test_edge_geometry_accepts_correct_direction(self):
        f = sv.parse_export(self.fixture(export_text(["1 2 1 0 0 2"])))
        m = sv.edge_geometry_metrics(f)
        self.assertTrue(m["congruent"] and m["inside_cutoff"] and m["positive_distances"])

    def test_edge_geometry_rejects_wrong_direction_and_cutoff(self):
        f = sv.parse_export(self.fixture(export_text(["1 2 -1 0 0 2"])))
        self.assertFalse(sv.edge_geometry_metrics(f)["congruent"])
        f = sv.parse_export(self.fixture(export_text(["1 2 31 0 0 2"])))
        m = sv.edge_geometry_metrics(f)
        self.assertTrue(m["congruent"])  # Correct periodic image, outside current cutoff.
        self.assertFalse(m["inside_cutoff"])

    def test_edge_geometry_preserves_self_image(self):
        f = sv.parse_export(self.fixture(export_text(["1 1 30 0 0 2"]).replace("cutoff_upper 10", "cutoff_upper 31")))
        m = sv.edge_geometry_metrics(f)
        self.assertTrue(m["congruent"] and m["inside_cutoff"])
        self.assertEqual(sv.assemble_csr(f)[0, 0], 8.)

    def test_edge_zero_distance_rejected_by_geometry(self):
        f = sv.parse_export(self.fixture(export_text(["1 1 0 0 0 2"])))
        self.assertFalse(sv.edge_geometry_metrics(f)["positive_distances"])

    def test_existing_output_refused(self):
        with self.assertRaises(FileExistsError):
            sv.main(["--export", "absent", "--stock-dump", "absent", "--export-dump", "absent",
                     "--reconstruction-manifest", "absent", "--reconstruction-sha256", "a" * 64, "--input-provenance-sha256", "b" * 64, "--output-dir", str(self.directory)])

    def test_failure_capture_is_preserved(self):
        output = self.directory / "failure-capture"
        with contextlib.redirect_stdout(io.StringIO()):
            result = sv.main(["--export", str(self.directory / "absent"),
                              "--stock-dump", "absent", "--export-dump", "absent",
                              "--reconstruction-manifest", "absent", "--reconstruction-sha256", "a" * 64, "--input-provenance-sha256", "b" * 64, "--output-dir", str(output)])
        self.assertEqual(result, 2)
        record = json.loads((output / "validation.json").read_text())
        self.assertEqual(record["status"], "FAIL")
        self.assertEqual(record["exception"]["type"], "FileNotFoundError")


class EvolvedInventoryTests(unittest.TestCase):
    def toy(self):
        meta = {**META, "fix_id": "1", "n_offdiag_entries": "1"}
        values = np.array([[1.,4.,.8,0.,0.,0.,-1.,-1.,0.,0.,0.,-1.,0.],
                           [2.,6.,.9,1.,0.,0.,-2.,-1.,0.,0.,0.,-1.,0.]], dtype=np.float64)
        frame = sv.Frame(meta, np.array([1, 2], dtype=np.int64), np.array([1, 2], dtype=np.int64),
                         values, np.eye(3)*30., np.zeros(3), np.ones(3,dtype=np.int64),
                         np.array([[0,1]],dtype=np.int64), np.array([[1.,0.,0.]]),
                         np.array([0.]), 0, 0)
        pairs = {"edge_rows": frame.edge_rows.copy(), "atom_id_pairs": np.array([[1,2]],dtype=np.int64),
                 "displacements": frame.edge_displacements.copy(), "values": frame.edge_values.copy(),
                 "distance_squared": np.array([1.]), "distances": np.array([1.])}
        cv = {"atom_ids": frame.ids, "atom_types": frame.types, "positions":values[:,3:6].copy(),
              "original_positions":values[:,3:6].copy(), "cell":frame.cell, "origin":frame.origin,
              "chi":values[:,0].copy(), "diagonal":values[:,1].copy(), "gamma":values[:,2].copy(),
              "b_s":values[:,6].copy(), "b_t":np.ones(2), "source_b_t":-np.ones(2),
              "total_charge":np.array(0.), "md_charges":np.zeros(2)}
        return frame, pairs, cv

    def test_zero_raw_pair_is_required_even_when_csr_equal(self):
        f,p,cv=self.toy()
        self.assertTrue(all(sv.compare_raw_inventory(f,p)[0].values()))
        original=sv.assemble_csr(f)
        f.edge_rows=np.empty((0,2),dtype=np.int64)
        f.edge_displacements=np.empty((0,3),dtype=np.float64)
        f.edge_values=np.empty(0,dtype=np.float64)
        self.assertEqual((original-sv.assemble_csr(f)).nnz,0)
        self.assertFalse(sv.compare_raw_inventory(f,p)[0]["complete_raw_pair_count"])

    def test_inventory_direction_and_fixed_value_tolerance(self):
        f,p,cv=self.toy()
        p["displacements"]=-p["displacements"]
        self.assertFalse(sv.compare_raw_inventory(f,p)[0]["complete_raw_pair_displacements"])
        p["displacements"]=f.edge_displacements.copy()
        p["values"]=np.array([1e-12])
        self.assertTrue(sv.compare_raw_inventory(f,p)[0]["complete_raw_pair_values"])
        p["values"]=np.array([3e-12])
        self.assertFalse(sv.compare_raw_inventory(f,p)[0]["complete_raw_pair_values"])
        self.assertEqual(sv.MATRIX_ATOL,2e-12)

    def test_inventory_failure_skips_matrix_numerical_match(self):
        f,p,cv=self.toy()
        p["atom_id_pairs"]=np.array([[1,3]],dtype=np.int64)
        d=sv.Dump(0,f.ids,f.types,np.column_stack((f.values[:,3:6],f.values[:,12])),f.origin,f.cell)
        result=sv.evaluate(f,None,d,d,None,{},p,byte_identical=True)
        self.assertEqual(result["status"],"FAIL")
        self.assertFalse(result["matrix_numerical_match_attempted"])
        self.assertIn("complete_raw_pair_atom_ids",result["failed_gates"])

    def test_reconstruction_contract_rejects_dtype_pair_duplicates_and_sign(self):
        f,p,cv=self.toy()
        a=sv.assemble_csr(f)
        sv.validate_reconstruction_arrays(a,cv,p)
        wrong={**cv,"source_b_t":np.ones(2)}
        with self.assertRaises(ValueError):sv.validate_reconstruction_arrays(a,wrong,p)
        wrong={**p,"edge_rows":p["edge_rows"].astype(np.int32)}
        with self.assertRaises(ValueError):sv.validate_reconstruction_arrays(a,cv,wrong)
        wrong={k:np.concatenate((v,v),axis=0) for k,v in p.items()}
        with self.assertRaises(ValueError):sv.validate_reconstruction_arrays(a,cv,wrong)

    def test_manifest_is_pinned_and_paths_exact(self):
        directory=Path(tempfile.mkdtemp(prefix="manifest-tests-",dir=Path(__file__).parent))
        outputs={}
        for i,name in enumerate(sv.RECONSTRUCTION_FILES):
            path=directory/name
            path.write_bytes(bytes([i+1]))
            outputs[name]={"bytes":1,"sha256":sv.digest(path)}
        manifest={"schema":"independent-qeq-periodic-reconstruction-v1",
                  "status":"PASS_INDEPENDENT_RECONSTRUCTION","case_id":"R1_1000",
                  "provenance":{**sv.PROVENANCE_PINS,"input_provenance_sha256":"b"*64},"outputs":outputs}
        path=directory/"manifest.json"
        path.write_text(json.dumps(manifest),encoding="utf-8")
        sv.authenticate_reconstruction(path,sv.digest(path),"b"*64)
        with self.assertRaises(ValueError):sv.authenticate_reconstruction(path,"a"*64,"b"*64)
        with self.assertRaises(ValueError):sv.authenticate_reconstruction(path,sv.digest(path),"c"*64)
        (directory/sv.RECONSTRUCTION_FILES[0]).write_bytes(b"x")
        with self.assertRaises(ValueError):sv.authenticate_reconstruction(path,sv.digest(path),"b"*64)

    def test_no_cli_tolerance_override_and_frozen_gates(self):
        self.assertEqual((sv.Q_SUM_ATOL,sv.Q_ALGEBRA_RTOL,sv.GEOMETRY_ATOL),(1e-10,5e-12,2e-12))
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                sv.main(["--expected-source-tolerance","1."])

    def test_old_parser_assembly_and_residual_functions_unchanged(self):
        import ast
        current=ast.parse(Path(sv.__file__).read_text(encoding="utf-8"))
        oldpath=Path(__file__).resolve().parents[3]/"water3000_source_qualification_20260909"/"v1"/"sparse_validation.py"
        old=ast.parse(oldpath.read_text(encoding="utf-8"))
        names={"parse_export","assemble_csr","parse_dump","residual_metrics","edge_geometry_metrics",
               "periodic_position_error","integer","floats","same_bytes"}
        def selected(tree):
            return {n.name:ast.dump(n,include_attributes=False) for n in tree.body
                    if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names}
        self.assertEqual(selected(current),selected(old))


if __name__ == "__main__":
    unittest.main(verbosity=2)

