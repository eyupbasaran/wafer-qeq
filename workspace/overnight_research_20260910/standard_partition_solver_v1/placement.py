"""Common centroid-Morton ownership and sparse traffic counts; no linear solve."""
import numpy as np
from scipy import sparse
from solver_core import canonical_groups,require

def place(groups,positions,cell,origin,width,height):
    n=len(positions);g=canonical_groups(groups,n)
    require(len(g)==width*height and type(width) is int and type(height) is int and width>0 and height>0,'Owner rectangle')
    cell=np.asarray(cell,dtype=np.float64);origin=np.asarray(origin,dtype=np.float64)
    require(cell.shape==(3,3) and origin.shape==(3,) and np.isfinite(cell).all() and np.isfinite(origin).all(),'Cell ABI')
    lengths=np.diag(cell);require(np.all(lengths>0) and np.array_equal(cell,np.diag(lengths)),'Orthorhombic periodic cell')
    require(positions.shape==(n,3) and np.isfinite(positions).all(),'Finite positions')
    gp=positions[g]-origin;delta=gp-gp[:,:1]
    delta-=lengths*np.rint(delta/lengths)
    centroid=np.mod((gp[:,:1]+delta).mean(axis=1),lengths)
    # For a tiny negative rounded mean, np.mod can round to exactly L. The old
    # ten-bit interleave then mapped quantized1024 to0. Normalize that same
    # periodic point explicitly, preserving its old Morton key.
    centroid=np.where(centroid==lengths,0.,centroid)
    quant=np.floor(centroid/lengths*1024).astype(np.uint64)
    require(np.all(quant<1024),'Existing ten-bit quantization range')
    key=np.zeros(len(g),dtype=np.uint64)
    for bit in range(10):
        for axis in range(3):key|=((quant[:,axis]>>np.uint64(bit))&np.uint64(1))<<np.uint64(3*bit+axis)
    order=np.lexsort((g[:,0],key));placed=g[order]
    return placed,dict(group_order=order,centroid=centroid[order],morton_key=key[order],quantized_centroid=quant[order])

def edge_phase(source,target):
    require(source!=target,'Phase is defined for distinct owners')
    delta=int(source)^int(target);bit=(delta&-delta).bit_length()-1
    return 2*bit+((int(source)>>bit)&1)

def traffic(h,groups,width,height):
    require(sparse.isspmatrix_csr(h) and h.has_canonical_format and h.has_sorted_indices,'Canonical CSR')
    g=canonical_groups(groups,h.shape[0]);P=len(g);F=2*((P-1).bit_length())
    require(P==width*height and h.shape==(3*P,3*P),'Fixed three-row geometry')
    require(np.isfinite(h.data).all() and np.all(h.data!=0),'Finite numerical nonzeros')
    owners=np.empty(3*P,dtype=np.int64);owners[g]=np.arange(P,dtype=np.int64)[:,None]
    records=[];halos=[];outbound=np.zeros(P,dtype=np.int64);destinations=[set() for _ in range(P)]
    recv_entries=np.zeros((P,F),dtype=np.int64);recv_groups=np.zeros((P,F),dtype=np.int64)
    send_entries=np.zeros((P,F),dtype=np.int64);send_groups=np.zeros((P,F),dtype=np.int64)
    wordhops=0
    for owner,rows in enumerate(g):
        cols=np.concatenate([h.indices[h.indptr[row]:h.indptr[row+1]] for row in rows])
        local=owners[cols]==owner;halo=np.unique(cols[~local]);halos.append(halo)
        peers,counts=np.unique(owners[halo],return_counts=True)
        per_hops=0
        for peer,count in zip(peers,counts):
            peer=int(peer);count=int(count);phase=edge_phase(peer,owner)
            require(count<=3,'Three owned values bound each packet')
            recv_entries[owner,phase]+=count;recv_groups[owner,phase]+=1
            send_entries[peer,phase]+=count;send_groups[peer,phase]+=1
            outbound[peer]+=count;destinations[peer].add(owner)
            per_hops+=count*(abs(peer%width-owner%width)+abs(peer//width-owner//width))
        wordhops+=per_hops;nnz=len(cols);halo_n=len(halo)
        matrix_bytes=4*nnz+((2*nnz+3)//4)*4+16
        records.append(dict(owner=owner,rows=rows.tolist(),total_nnz=nnz,local_nnz=int(local.sum()),remote_nnz=int((~local).sum()),
                            halo_inputs=halo_n,source_peers=len(peers),unicast_scalar_word_hops=per_hops,
                            csr_matrix_bytes=matrix_bytes,fp32_dense_triangular_factor_bytes=24,
                            partial_matrix_two_rhs_halo_factor_bytes=matrix_bytes+8*halo_n+24))
    for owner,r in enumerate(records):r.update(outbound_deliveries=int(outbound[owner]),outbound_peers=len(destinations[owner]))
    totalhalo=sum(len(h) for h in halos)
    require(totalhalo==int(outbound.sum())==int(recv_entries.sum())==int(send_entries.sum()),'Halo scalar delivery conservation')
    require(int(recv_groups.sum())==int(send_groups.sum()),'Peer packet conservation')
    require(sum(r['total_nnz'] for r in records)==h.nnz,'Matrix nonzero coverage')
    require(not np.any((send_groups>0)&(recv_groups>0)),'Bit-cut roles are disjoint')
    summary=dict(owners=P,rows=3*P,phases=F,total_nnz=int(h.nnz),
                 local_nnz=sum(r['local_nnz'] for r in records),remote_nnz=sum(r['remote_nnz'] for r in records),
                 aggregate_unique_halo=totalhalo,aggregate_outbound_deliveries=int(outbound.sum()),
                 aggregate_peer_packets=int(send_groups.sum()),unicast_scalar_word_hops=wordhops,
                 compiled_code_bytes=None,stack_bytes=None,full_resident_bytes=None,device_fit=None,
                 limitations='Counts and one-copy-per-destination Manhattan proxy, not measured routes, multicast, contention or cycles. Partial byte fields omit vectors, send/receive metadata, protocol arrays, scratch, code and stack. Uniform capacities require a separate complete storage contract.')
    for metric in ('total_nnz','local_nnz','remote_nnz','halo_inputs','source_peers','outbound_deliveries','outbound_peers',
                   'csr_matrix_bytes','partial_matrix_two_rhs_halo_factor_bytes'):
        values=np.array([r[metric] for r in records]);peak=int(values.max())
        summary['maximum_'+metric]=peak;summary['owners_at_maximum_'+metric]=np.flatnonzero(values==peak).tolist()
    summary['phase_totals']=[dict(phase=j,scalar_deliveries=int(send_entries[:,j].sum()),packets=int(send_groups[:,j].sum()),
          max_owner_send_entries=int(send_entries[:,j].max()),max_owner_receive_entries=int(recv_entries[:,j].max()),
          max_owner_send_packets=int(send_groups[:,j].max()),max_owner_receive_packets=int(recv_groups[:,j].max())) for j in range(F)]
    arrays=dict(owner_by_original_row=owners,groups_original_rows=g,
                halo_offsets=np.concatenate(([0],np.cumsum([len(x) for x in halos]))),halo_original_columns=np.concatenate(halos),
                phase_send_entries=send_entries,phase_receive_entries=recv_entries,
                phase_send_packets=send_groups,phase_receive_packets=recv_groups)
    return dict(summary=summary,per_owner=records),arrays
