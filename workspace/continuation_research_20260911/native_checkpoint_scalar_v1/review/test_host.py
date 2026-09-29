"""Synthetic cross-wire tests; never opens real corpus/source arrays."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
import numpy as np
import audit_host as a
from test_exact import synthetic


def model():
    path=a.ROOT/'host_model.py'
    a.need(a.common.identity(path)['sha256']==a.PRODUCER_PINS['host_model.py'],'Pinned pure producer model for synthetic integration')
    spec=importlib.util.spec_from_file_location('synthetic_only_host_model',path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value


def fixture(kind='zero_q'):
    m=model();inp=synthetic(kind)
    q,hq,chi=[inp[:,:,47*k:47*(k+1)].copy().reshape(-1)[:3000].view('f4') for k in range(3)]
    old=m.original(q,hq,chi)
    d={k:np.asarray(v,dtype='f4') for k,v in dict(q_before=q,q=q,Hq=hq,chi=chi,**old).items()}
    a.check_data(d)
    values=dict(d,input_bits=inp,native_charge_projection=m.project_native(q),
                **{'model_'+k:v for k,v in m.tail(q,hq,chi).items()})
    return values


class HostTests(unittest.TestCase):
    def test_full_synthetic_model_zero_q_and_nonzero(self):
        for kind in ('zero_q','balanced'):
            values=fixture(kind)
            self.assertEqual(a.original_control({k:values[k] for k in a.DATA_KEYS}),kind=='balanced')
            result=a.match_model(values)
            self.assertEqual(result['shadow_accepted'],kind=='balanced')
            self.assertEqual(result['charge_projection_changed_entries'],0)

    def test_model_mutations_rejected(self):
        for key,index in [('model_local_packets',(0,0,0,0)),('model_global_packets',(0,1)),
                          ('model_means',(0,)),('model_scalars',(2,)),('model_g1',(7,7,46)),
                          ('native_charge_projection',(0,))]:
            values=fixture();values[key]=values[key].copy();values[key].view('u4')[index]^=np.uint32(1)
            with self.subTest(key=key),self.assertRaises(ValueError):a.match_model(values)

    def test_original_control_unknown_and_dtype(self):
        values=fixture();d={k:values[k] for k in a.DATA_KEYS}
        d['eta']=np.asarray(0.,dtype='f4')
        with self.assertRaises(ValueError):a.original_control(d)
        values=fixture();values['unknown']=np.asarray(0,np.uint32)
        with self.assertRaises(ValueError):a.match_model(values)
        values=fixture();values['model_scalars']=values['model_scalars'].astype('f8')
        with self.assertRaises(ValueError):a.match_model(values)

    def test_custody_and_archive_fail_closed(self):
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'record.json';path.write_text('{"a":1}',encoding='utf8')
            custody=a.common.Custody();pin=custody.bind(path)
            path.write_text('{"a":2}',encoding='utf8')
            with self.assertRaises(ValueError):custody.bind(path,spec=pin)
            path.write_text('{"a":1,"a":2}',encoding='utf8')
            with self.assertRaises(ValueError):a.common.load_json(path)
            arc=Path(tmp)/'bad.npz'
            with zipfile.ZipFile(arc,'w') as z:z.writestr('unwanted.npy',b'x')
            with self.assertRaises(ValueError):a.common.archive(arc,{'wanted'})

    def test_source_driver_dtype_schema(self):
        values={'eta':np.asarray(1.,np.float32),'q':np.zeros(3,np.float32)}
        good={k:dict(shape=list(v.shape),dtype=str(v.dtype)) for k,v in values.items()}
        a.source_inventory(values,good)
        wrong={k:dict(shape=list(v.shape),dtype=v.dtype.str) for k,v in values.items()}
        with self.assertRaises(ValueError):a.source_inventory(values,wrong)


if __name__=='__main__':unittest.main()
