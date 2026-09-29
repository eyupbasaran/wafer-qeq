"""Host-only same-block Kahan carry; no device transport or solver."""
import numpy as np

F=np.float32

def require(value,message):
    if not bool(value):raise ValueError(message)

def decode(a):
    blocks={};all_entries=[]
    for y in range(8):
        for x in range(8):
            nz,nc,nr=[int(a['input_'+name][y,x,0]) for name in ('local_nnz','local_nnz_cols','local_nnz_rows')]
            require(0<=nz<=200 and 0<=nc<=24 and 0<=nr<=24,'Block capacities')
            rows=a['input_y_rows_init_buf'][y,x,:nr].astype(int)
            columns=a['input_mat_col_idx_buf'][y,x,:nc].astype(int)
            require(np.all(np.diff(rows)>0) and np.all((rows>=0)&(rows<24)),'Sorted row map')
            require(np.all(np.diff(columns)>0) and np.all((columns>=0)&(columns<24)),'Sorted column map')
            entries=[];end=0
            for k,col in enumerate(columns):
                begin=int(a['input_mat_col_loc_buf'][y,x,k]);length=int(a['input_mat_col_len_buf'][y,x,k])
                require(begin==end and length>0 and begin+length<=nz,'Column segments')
                slots=a['input_mat_rows_buf'][y,x,begin:begin+length].astype(int)
                require(np.all((slots>=0)&(slots<nr)) and np.all(np.diff(slots)>0),'Compressed slots')
                for pos,slot in enumerate(slots,begin):
                    value=F(a['input_mat_vals_buf'][y,x,pos]);row=int(rows[slot])
                    require(np.isfinite(value),'Finite coefficient')
                    bits=int(np.asarray(value).view('u4'))
                    entries.append((row,int(col),value))
                    all_entries.append((24*y+row,24*x+int(col),bits))
                end=begin+length
            require(end==nz,'All local entries consumed')
            blocks[y,x]=entries
    return blocks,sorted(all_entries)

def carry(blocks,qbits):
    require(qbits.shape==(192,) and qbits.dtype==np.dtype('u4'),'Q ABI')
    q=qbits.view('f4');require(np.isfinite(q).all(),'Finite input')
    prefixes=np.zeros((8,8,24,2),dtype='f4')
    outputs=np.zeros(192,dtype='f4');products=0
    for y in range(8):
        total=np.zeros(24,dtype='f4');correction=np.zeros(24,dtype='f4')
        for x in range(8):
            for row,col,value in blocks[y,x]:
                product=np.multiply(value,q[24*x+col],dtype=F)
                adjusted=np.subtract(product,correction[row],dtype=F)
                updated=np.add(total[row],adjusted,dtype=F)
                correction[row]=np.subtract(np.subtract(updated,total[row],dtype=F),adjusted,dtype=F)
                total[row]=updated;products+=1
            prefixes[y,x,:,0]=total;prefixes[y,x,:,1]=correction
        outputs[24*y:24*y+24]=total
    require(np.isfinite(prefixes).all() and np.isfinite(outputs).all(),'Finite carry states')
    return dict(prefix_bits=prefixes.view('u4'),output_bits=outputs.view('u4'),products=products)
