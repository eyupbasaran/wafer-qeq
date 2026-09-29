"""Local-only independent ABI7 arithmetic oracle; no SDK or expected remote files."""
import numpy as np
import contract as c
def rounded(a):
    a=np.float32(a);c.regular(np.asarray(a).view('u4'));return a
def add(a,b):return rounded(np.float32(a)+np.float32(b))
def sub(a,b):return rounded(np.float32(a)-np.float32(b))
def product(a,b):return rounded(np.float32(a)*np.float32(b))
def reduce35(words):
    values=np.asarray(words,dtype='u4').reshape(5,7).view('f4');rows=[]
    for y in range(5):
        v=values[y,6]
        for x in range(6):v=add(v,values[y,x])
        rows.append(v)
    out=rows[4]
    for y in range(4):out=add(out,rows[y])
    return np.asarray(out).view('u4').item()
def expected_h(a,i):
    mask=(3,2,1,3)[i%4];mode=i//4;width=2 if mask==3 else 1
    owned=a['input_bits'][i].reshape(35,6);replica=np.zeros(210,dtype='u4');lanes=[k for k in range(2) if mask&(1<<k)]
    for packed,lane in enumerate(lanes):
        words=owned[:,3*lane:3*lane+3].reshape(105).copy();words[(words&0x7fffffff)==0]=0
        replica[packed:105*width:width]=words
    output=np.full((35,6),c.POISON,dtype='u4');values=a['csr_values'].reshape(35,196).view('f4')
    cols=a['csr_columns'].reshape(35,196);ptr=a['csr_rowptr'].reshape(35,4)
    for owner in range(35):
        for r in range(3):
            for packed,lane in enumerate(lanes):
                total=np.float32(0);correction=np.float32(0)
                for k in range(int(ptr[owner,r]),int(ptr[owner,r+1])):
                    p=product(values[owner,k],replica.view('f4')[width*int(cols[owner,k])+packed]);updated=add(total,p)
                    if mode:
                        delta=add(sub(total,updated),p) if abs(total)>=abs(p) else add(sub(p,updated),total)
                        correction=add(correction,delta)
                    total=updated
                if mode:total=add(total,correction)
                output[owner,3*lane+r]=np.asarray(total).view('u4')
    return output.reshape(5,7,6),replica
def audit(cap,a):
    out=c.check_capture(cap,a);output_words=replica_words=sum_words=0
    for i in range(8):
        expected,replica=expected_h(a,i);stage='h%d'%(i+1)
        c.need(np.array_equal(cap[stage+'_output_bits'],expected),'Bitwise paired H output epoch '+str(i+1))
        c.need(np.all(cap[stage+'_global_q']==replica),'Complete packed replica epoch '+str(i+1))
        e=np.array([reduce35(a['sum_input_bits'][i,:,:,lane]) for lane in range(2)]+[c.bits(35).item(),0],dtype='u4')
        c.need(np.all(cap['s%d_sum_result_bits'%(i+1)]==e),'Exact source-order four-word SUM '+str(i+1))
        output_words+=int(expected.size);replica_words+=35*210;sum_words+=35*4
    for first,last in ((1,4),(5,8)):
        c.need(np.array_equal(cap['h%d_output_bits'%first],cap['h%d_output_bits'%last]),'Repeat-call output/reset equality')
    out.update(status='PASS_PAIRED_COMPONENT_ARITHMETIC_AND_PROTOCOL',all_output_words_exact=True,
        output_words_checked=output_words,replica_words_checked=replica_words,SUM_words_checked=sum_words,
        complete_gather_verified=True,numerical_correctness_proven=True,native_execution_proven=False,
        receipt_ACK_and_driver_custody_required=True,scope='Eight fixed inputs/masks only; no solver or timing qualification')
    return out
