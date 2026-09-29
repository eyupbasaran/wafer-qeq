"""Independent structural model recheck directly from source CSR, no device data."""
import hashlib,json
from pathlib import Path
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
source=HERE.parent/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
h=sparse.load_npz(source)
assert h.shape==(3000,3000) and h.nnz==1259866 and h.has_canonical_format
row=np.repeat(np.arange(3000,dtype=np.int64),np.diff(h.indptr))
col=h.indices.astype(np.int64)
dst=row//3;src=col//3
remote=src!=dst
# A unique remote vector entry per row-owner, independently of packed metadata.
subscriptions=np.unique(dst[remote]*3000+col[remote])
d=subscriptions//3000;s=(subscriptions%3000)//3
value_hops=int(np.sum(np.abs(s%40-d%40)+np.abs(s//40-d//40)))
peers=np.unique(dst[remote]*1000+src[remote]);d=peers//1000;s=peers%1000
packet_hops=int(np.sum(np.abs(s%40-d%40)+np.abs(s//40-d//40)))
dif=s^d;bits=np.log2(dif&(-dif)).astype(np.int64)
phase=2*bits+((s>>bits)&1)
send=np.bincount(phase*1000+s,minlength=20000).reshape(20,1000)
recv=np.bincount(phase*1000+d,minlength=20000).reshape(20,1000)
assert not np.any((send!=0)&(recv!=0))
depths=np.maximum(send.max(axis=1),recv.max(axis=1))
# A unique output row partial per native matrix block, directly from CSR.
partials=np.unique(((row//120)*40+col//75)*120+row%120)
block=partials//120;localrow=partials%120
horizontal_hops=int(np.sum(np.abs(block%40-localrow//3)))
remote_partials=int(np.count_nonzero(block%40!=localrow//3))
r=np.arange(1000);t=40*(r%25)+r//25
redistribution_hops=3*int(np.sum(np.abs(r%40-t%40)+np.abs(r//40-t//40)))
result=dict(status='PASS_INDEPENDENT_CSR_TRAFFIC_MODEL_RECHECK',
 source_nnz=h.nnz,unique_remote_subscriptions_per_rhs=int(len(subscriptions)),
 paired_peer_packets=int(len(peers)),custom_value_hops_per_rhs=value_hops,
 custom_packet_hops=packet_hops,native_block_partials=int(len(partials)),
 native_remote_partials=remote_partials,native_vertical_value_hops_per_rhs=3000*24,
 native_horizontal_value_hops_per_rhs=horizontal_hops,
 native_relocated_values_per_rhs=3*int(np.count_nonzero(r!=t)),
 native_permutation_value_hops_per_rhs=redistribution_hops,
 phase_endpoint_maxima=depths.tolist(),sum_phase_endpoint_maxima=int(depths.sum()),
 ratio_numerical_value_hops_native=value_hops/(72000+horizontal_hops),
 ratio_including_native_permutation=value_hops/(72000+horizontal_hops+redistribution_hops),
 assumptions=['Custom unicast distance is shortest Manhattan, not observed routes.',
 'Native input broadcast uses source-declared vertical forwarding.',
 'Native horizontal partials combine only at their output owner.',
 'Numerical-value-hop model only; metadata/control and cycles are distinct.'])
expected=(548660,236136,11747679,5069118,115163,112295,1534757,63816,980)
actual=(len(subscriptions),len(peers),value_hops,packet_hops,len(partials),remote_partials,horizontal_hops,redistribution_hops,int(depths.sum()))
assert actual==expected,(actual,expected)
with (HERE/'traffic-model-independent-v1.json').open('x') as f:json.dump(result,f,indent=2)
print(json.dumps(result,indent=2))
