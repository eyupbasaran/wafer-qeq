"""Portable wire-only contract; numerical oracle remains local."""
import hashlib,json
from pathlib import Path
import numpy as np
SHAPES=dict(run_config=4,csr_values=448,csr_columns=448,global_q=257,scalar_products=448,vector_products=448,output_bits=2,status=12,time_words=12)
INPUTS=('run_config','csr_values','csr_columns','global_q')
STATUS='PASS_ROW_PRODUCT_PROBE_READBACK_ONLY'
def need(v,s):
 if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def save(path,obj):
 with Path(path).open('x',encoding='utf8') as f:json.dump(obj,f,indent=2,allow_nan=False)
def decoded(name,a):return a&0xffff if name in ('csr_columns','time_words') else a
