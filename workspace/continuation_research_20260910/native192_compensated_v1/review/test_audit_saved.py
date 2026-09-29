import io
import json
from pathlib import Path
import tarfile
import tempfile
from types import SimpleNamespace
import unittest

import numpy as np

import audit_saved as audit

MATRIX={"mat_vals_buf":(200,"f4"),"mat_rows_buf":(200,"u2"),
        "mat_col_loc_buf":(24,"u2"),"mat_col_len_buf":(24,"u2"),"mat_col_idx_buf":(24,"u2"),
        "y_rows_init_buf":(24,"u2"),"local_nnz":(1,"u2"),"local_nnz_cols":(1,"u2"),"local_nnz_rows":(1,"u2")}
SPEC={"y_local_buf":(3,"f4"),"wrapper_status":(12,"u4"),"time_words":(6,"u4"),
      "cumulative_errors":(1,"u4"),"body_status":(4,"u4"),"precheck_result":(3,"f4"),
      "ready_result":(3,"f4"),"done_result":(3,"f4"),"x_tx_buf":(3,"f4"),
      "transpose_status":(12,"u4"),"transpose_init_result":(3,"f4"),
      "transpose_phase_results":(6,"f4"),"transpose_received":(4,"u4"),
      "arithmetic_status":(12,"u4"),"directional_history":(120,"u4"),
      "owner_arrivals":(48,"u4"),"owner_final_state":(6,"u4")}
ECHO=("local_nnz","local_nnz_cols","local_nnz_rows","mat_vals_buf","mat_rows_buf",
      "mat_col_loc_buf","mat_col_len_buf","mat_col_idx_buf","y_rows_init_buf")


def fake_driver():
    def validate(raw,arrays,epoch,work,mode,label):
        return {"start":100,"end":200,"cycles":100,
                "accuracy":{"max_absolute_error":0.,"max_error_over_abs_product_sum":0.} if work else None}
    return SimpleNamespace(MATRIX=MATRIX,SPEC=SPEC,SEQUENCE=audit.SEQUENCE,
                           base=SimpleNamespace(ECHO_ORDER=ECHO),validate_epoch=validate)


def fake_capture(root):
    """Shape-only orchestration test, never real matrix or real solver output."""
    driver=fake_driver();ops,order=audit.protocol(driver)
    (root/"raw").mkdir()
    arrays={"input_"+name:np.zeros((8,8,extent),dtype=kind) for name,(extent,kind) in MATRIX.items()}
    arrays["global_rhs_bits"]=np.zeros((192,3),dtype="u4")
    arrays["source_rows"]=np.arange(7180,dtype="u4")//192
    arrays["source_columns"]=np.arange(7180,dtype="u4")%192
    arrays["source_value_bits"]=np.zeros(7180,dtype="u4")
    records=[]
    for label,name,extent,kind in order:
        a=np.zeros((8,8,extent),dtype="u4" if kind=="u2" else kind)
        if name=="run_config":
            epoch=int(label.split("-")[1]);_,work,mode,_=audit.SEQUENCE[epoch-1]
            a[:]=[epoch,work,mode]
        if label=="initial-y":a[:]=-12345.25
        if name=="time_words":a[7,7]=[100,0,0,200,0,0]
        file="raw/"+label+".npz"
        with (root/file).open("xb") as f:np.savez_compressed(f,**{name:a})
        records.append(dict(label=label,symbol=name,file=file,complete=True,shape=list(a.shape),dtype=a.dtype.str,**audit.identity(root/file)))
    calls=[]
    for epoch,work,mode,label in audit.SEQUENCE:
        report=driver.validate_epoch(None,arrays,epoch,work,mode,label)
        (root/f"epoch-{epoch:02d}-validation.json").write_text(json.dumps(report))
        calls.append(report)
    capture=dict(error=None,stop_error=None,records=records,calls=calls,operations=ops)
    (root/"capture.json").write_text(json.dumps(capture))
    (root/"result.json").write_text(json.dumps(dict(status="PASS_NATIVE_COMPENSATED_PROTOCOL_TEN_EPOCHS",epochs=calls,
        raw_record_count=len(records),entrypoint_calls=10,scalar_calls=8,output_scalars=1536,
        independent_stage_replay_required=True,no_solver_quality_or_speedup_claim=True)))
    return arrays,driver,capture


class Tests(unittest.TestCase):
    def test_protocol_and_clock(self):
        ops,records=audit.protocol(fake_driver())
        self.assertEqual((len(ops),len(records),sum(64*r[2] for r in records)),(269,229,231104))
        self.assertEqual(sum(x["operation"]=="launch" for x in ops),10)
        self.assertEqual(audit.clock48(np.array([1,2,3],dtype="u4")),1+(2<<16)+(3<<32))
        with self.assertRaises(ValueError):audit.clock48(np.array([65536,0,0],dtype="u4"))

    def test_paths_and_archive_are_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for name in ("../x","a/../x","/x","C:/x","a\\x",""):
                with self.assertRaises(ValueError):audit.safe_path(root,name)
            archive=root/"a.tar.gz"
            data=b"tiny synthetic custody payload"
            with tarfile.open(archive,"w:gz") as t:
                member=tarfile.TarInfo("x");member.size=len(data);t.addfile(member,io.BytesIO(data))
            import hashlib
            expected={"x":{"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}}
            audit.archive_identity(archive,expected)
            with self.assertRaises(ValueError):audit.archive_identity(archive,{})
            expected["x"]["sha256"]="0"*64
            with self.assertRaises(ValueError):audit.archive_identity(archive,expected)

    def test_complete_fake_capture_and_missing_receipt_stop(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);arrays,driver,capture=fake_capture(root)
            calls=[]
            def replay(inputs,vector,raw,geometry,capacities,mode,coordinates):
                self.assertEqual(len(coordinates),7180);calls.append(mode)
                return dict(max_absolute_error=0.,max_error_over_abs_product_sum=0.)
            metadata=dict(geometry={},capacities={})
            result=audit.read_capture(root,arrays,metadata,driver,SimpleNamespace(replay_native=replay))
            self.assertEqual(calls,[0,1,0,1,0,1,0,1])
            self.assertEqual(result["repeat_bit_differences"],{"q-mode0":0,"q-mode1":0})
            capture["operations"]=capture["operations"][:-1]
            (root/"capture.json").write_text(json.dumps(capture))
            with self.assertRaisesRegex(ValueError,"operation receipts"):
                audit.read_capture(root,arrays,metadata,driver,SimpleNamespace(replay_native=replay))
            self.assertEqual(len(calls),8)


if __name__=="__main__":unittest.main()
