"""Create a new report from preserved evidence. No simulation or remote access."""
from pathlib import Path
import hashlib
import json
from collections import Counter
import numpy as np
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / 'output' / 'pdf'
QA = HERE / 'tmp' / 'pdfs'
OUT.mkdir(parents=True, exist_ok=True)
QA.mkdir(parents=True, exist_ok=True)
PDF = OUT / 'QEq_on_Cerebras_Research_Report.pdf'
DATA = ROOT / 'profiling_20260905/package-v1/repo/data/generated/lammps-reaxff-cho105-exact-v1'
assert hashlib.sha256((DATA / 'arrays.npz').read_bytes()).hexdigest() == '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
with np.load(DATA / 'arrays.npz', allow_pickle=False) as a:
    H = a['hessian'][0].copy()
    UNION = np.any(a['hessian'] != 0, axis=0)
    Z = a['atomic_numbers'].copy()
assert H.shape == (105, 105) and np.count_nonzero(H) == 4239
assert int(UNION.sum()) == 4253
assert Counter(Z.tolist()) == {1: 60, 6: 25, 8: 20}
DEG = np.count_nonzero(H, axis=1) - 1

for name, filename in [('Body', 'calibri.ttf'), ('Bold', 'calibrib.ttf'), ('Italic', 'calibrii.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(Path('C:/Windows/Fonts') / filename)))
pdfmetrics.registerFontFamily('Body', normal='Body', bold='Bold', italic='Italic', boldItalic='Bold')
INK = colors.HexColor('#181C20')
MUTED = colors.HexColor('#555E65')
BLUE = colors.HexColor('#336B94')
PALE = colors.HexColor('#EAF1F6')
GOLD = colors.HexColor('#B8842C')
LIGHT = colors.HexColor('#F6F7F8')
BORDER = colors.HexColor('#D9D9D9')
WHITE = colors.white
M = 44
W = 524
c = canvas.Canvas(str(PDF), pagesize=(612, 792), pageCompression=1)
c.setTitle('Charge equilibration on Cerebras')
c.setAuthor('Eyup Ahmet Basaran')
c.setSubject('Data ownership communication and current experimental evidence')

def para(text, y, x=M, width=W, size=11, leading=14.2, font='Body', color=INK, after=6):
    style = ParagraphStyle('p', fontName=font, fontSize=size, leading=leading, textColor=color)
    text = text.replace('<sub>', f'<sub><font size="{size*.7:.1f}">').replace('</sub>', '</font></sub>')
    p = Paragraph(text, style)
    _, h = p.wrap(width, 900)
    p.drawOn(c, x, y-h)
    return y-h-after

def label(text, x, y, size=10, font='Body', color=INK, align='left'):
    c.setFillColor(color); c.setFont(font, size)
    {'left': c.drawString, 'center': c.drawCentredString, 'right': c.drawRightString}[align](x, y, text)

def heading(text, y, size=16):
    return para(text, y, size=size, leading=size+3, font='Bold', color=colors.black, after=8)

def note(text, y):
    return para(text, y, size=9.1, leading=11.4, color=MUTED, after=8)

def table(rows, widths, y, size=10, leading=12, header=True):
    ps = ParagraphStyle('cell', fontName='Body', fontSize=size, leading=leading, textColor=INK)
    ph = ParagraphStyle('head', parent=ps, fontName='Bold', textColor=WHITE)
    cells = [[Paragraph(str(t), ph if header and ri == 0 else ps) for t in row] for ri, row in enumerate(rows)]
    t = Table(cells, colWidths=widths, hAlign='LEFT')
    cmds = [('GRID',(0,0),(-1,-1),.5,BORDER), ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
            ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
            ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]
    if header: cmds += [('BACKGROUND',(0,0),(-1,0),BLUE)]
    for r in range(1 if header else 0,len(rows)):
        if r % 2 == 0: cmds += [('BACKGROUND',(0,r),(-1,r),LIGHT)]
    t.setStyle(TableStyle(cmds)); _, h = t.wrap(W,900); t.drawOn(c,M,y-h)
    return y-h-9

def arrow(x1,y1,x2,y2,color=MUTED,dashed=False):
    c.setStrokeColor(color); c.setFillColor(color); c.setLineWidth(.9)
    c.setDash(3,2) if dashed else c.setDash()
    c.line(x1,y1,x2,y2); c.setDash()
    angle=np.arctan2(y2-y1,x2-x1)
    p=c.beginPath();p.moveTo(x2,y2)
    for a in [angle+2.65,angle-2.65]:p.lineTo(x2+6*np.cos(a),y2+6*np.sin(a))
    p.close(); c.drawPath(p,fill=1,stroke=0)

def footer(n, appendix=False):
    label('Eyup Ahmet Basaran  |  8 September 2026',M,27,8.6,color=MUTED)
    label(('Appendix  |  ' if appendix else 'Main report  |  ')+str(n),568,27,8.6,color=MUTED,align='right')
    c.showPage()

def safe(y, page):
    assert y >= 48, f'Page {page} content extends too low: {y}'

def equation(y):
    para('minimize E(q) = χ<super>T</super>q + ½q<super>T</super>Hq',y,width=340,size=16,leading=22,after=0)
    para('subject to 1<super>T</super>q = Q',y,x=397,width=171,size=14,leading=22,after=0)
    y-=33
    for text,x,w in [('Hs = −χ',44,105),('Ht = 1',166,85),('q = s − λt',272,119),('λ =',415,32)]:
        para(text,y-6,x,w,14,19,after=0)
    para('1<super>T</super>s − Q',y+2,457,76,13,16,after=0)
    c.setStrokeColor(INK);c.setLineWidth(.65);c.line(454,y-17,527,y-17)
    para('1<super>T</super>t',y-20,473,52,13,16,after=0)
    return y-47

def pipeline(top):
    boxes=[(44,112,'Atomic configuration','positions and atom types'),(184,110,'QEq system','H, χ and total charge Q'),
           (322,111,'Two PCG solves','s and t share H'),(461,107,'Atomic charges','q = s − λt')]
    y=top-67
    for x,w,t,s in boxes:
        c.setFillColor(WHITE);c.setStrokeColor(BORDER);c.setLineWidth(.7);c.rect(x,y,w,52,fill=1,stroke=1)
        label(t,x+w/2,y+33,10.7,'Bold',align='center')
        para(s,y+22,x+5,w-10,9.4,11,after=0)
    for i in range(3):arrow(boxes[i][0]+boxes[i][1]+3,y+26,boxes[i+1][0]-4,y+26)
    label('Host preparation',44,top-82,9.2,color=MUTED)
    label('Measured device solver region',322,top-82,9.2,color=MUTED)
    return top-99

def toy(top):
    # An explicit teaching matrix. Only its zero/nonzero pattern is shown.
    a=np.eye(6,dtype=bool)
    for i,j in [(0,1),(0,2),(1,3),(2,3),(2,4),(3,5),(4,5)]:a[i,j]=a[j,i]=True
    x=62; y=top-185; s=23
    label('Illustrative 6 by 6 matrix',44,top-12,11,'Bold')
    label('Column j identifies the input Pj',44,top-27,9.2,color=MUTED)
    for i in range(6):
        label(str(i),x-10,y+(5-i)*s+7,9,align='right')
        label(str(i),x+i*s+s/2,y+6*s+7,9,align='center')
        for j in range(6):
            color=(BLUE if i//2==j//2 else GOLD) if a[i,j] else WHITE
            c.setFillColor(color);c.setStrokeColor(BORDER);c.rect(x+j*s,y+(5-i)*s,s,s,fill=1,stroke=1)
            if a[i,j]:label('•',x+j*s+s/2,y+(5-i)*s+7,12,color=WHITE,align='center')
    c.setStrokeColor(INK);c.setLineWidth(1)
    for i in [2,4]:c.line(x,y+i*s,x+6*s,y+i*s);c.line(x+i*s,y,x+i*s,y+6*s)
    label('Blue  local input',44,y-15,9,color=BLUE)
    label('Gold  remote input',134,y-15,9,color=GOLD)
    rx=235;rw=333
    label('Minimum input data required by each PE',rx,top-12,11,'Bold')
    para('Each Pj is a pair of FP32 search directions:<br/>Pj = (p<super>s</super><sub>j</sub>, p<super>t</super><sub>j</sub>). Matrix rows stay on their owner.',top-22,rx,rw,10,12,after=0)
    yy=top-62
    for pe,own,remote,out in [('PE 0','P0 P1','P2 P3','V0 V1'),('PE 1','P2 P3','P0 P1 P4 P5','V2 V3'),('PE 2','P4 P5','P2 P3','V4 V5')]:
        label(pe,rx,yy,10.3,'Bold')
        row0=2*int(pe[-1]);label(f'rows {row0}, {row0+1}',rx,yy-11,8.5,color=MUTED)
        label('owns '+own,rx+45,yy,10)
        label('needs '+remote,rx+135,yy,10,color=GOLD)
        label('→ '+out,rx+272,yy,10)
        yy-=28
    para('Row 0 computes V<sub>0</sub> = H<sub>00</sub>P<sub>0</sub> + H<sub>01</sub>P<sub>1</sub> + H<sub>02</sub>P<sub>2</sub>. A selective exchange would send P0 and P1 from PE 0 to PE 1 and return P2 and P3. PE 0 retains its own P0 and P1.',yy+4,rx,rw,10,12,after=0)
    return y-31

def results_chart(top):
    label('Whole solver cycles at the common accuracy settings',M,top-11,11,'Bold')
    label('CHO105 frame zero  |  FP32  |  lower is better  |  two identical captures per variant',M,top-25,9.1,color=MUTED)
    left=220;scale=290/1_000_000; yy=top-47
    for title,value,fill in [('R1  105 PEs',832521,BLUE),('R3  35 PEs',988488,colors.HexColor('#91AEC3')),('R3 unrolled  35 PEs',925451,GOLD)]:
        label(title,44,yy-2,10.2)
        c.setFillColor(fill);c.setStrokeColor(fill);c.rect(left,yy-6,value*scale,12,fill=1,stroke=0)
        label(f'{value:,}',left+value*scale+5,yy-3,9.6)
        yy-=25
    c.setStrokeColor(BORDER);c.setLineWidth(.5);c.line(left,yy+9,left+290,yy+9)
    for val in [0,500000,1000000]:
        xx=left+val*scale;c.line(xx,yy+6,xx,yy+10)
        label('0' if val==0 else f'{val//1000}k',xx,yy-5,8.6,color=MUTED,align='center')
    return yy-17

def matrix_figure(top):
    x=66;s=2.0;y=top-242
    label('CHO105 matrix nonzero pattern',44,top-12,11.5,'Bold')
    label('Frame zero  |  original atom order  |  each mark is Hij ≠ 0',44,top-27,9.3,color=MUTED)
    c.setStrokeColor(BORDER);c.rect(x,y,105*s,105*s,fill=0,stroke=1)
    for i,j in np.argwhere(H!=0):
        c.setFillColor(GOLD if i==j else BLUE);c.rect(x+j*s,y+(104-i)*s,s,s,fill=1,stroke=0)
    for v in [0,25,50,75,104]:
        label(str(v),x+v*s+s/2,y-13,8.7,align='center')
        label(str(v),x-7,y+(104-v)*s,8.7,align='right')
    label('Input column index',x+105*s/2,y-28,9.2,align='center')
    c.saveState();c.translate(40,y+105*s/2);c.rotate(90);label('Output row index',0,0,9.2,align='center');c.restoreState()
    xx=328; ww=231
    label('Logical peers required by each row',xx,top-48,11,'Bold')
    bins=np.arange(10,81,10); counts,_=np.histogram(DEG,bins=bins)
    baseline=y+27; bw=26;hh=92
    for k,n in enumerate(counts):
        x0=xx+k*bw;ht=float(n)/max(counts)*hh
        c.setFillColor(BLUE);c.rect(x0,baseline,bw-5,ht,fill=1,stroke=0)
        label(str(n),x0+(bw-5)/2,baseline+ht+4,9,align='center')
        label(f'{bins[k]}-{bins[k+1]-1}',x0+(bw-5)/2,baseline-13,7.8,align='center')
    label('Number of required remote input owners',xx,baseline-28,9,color=MUTED)
    para('R1 degree: mean 39.37, maximum 65.<br/>There are 104 possible remote peers.',top-67,xx,ww,10,12,after=0)
    label('Rows per bin',xx,top-106,9,color=MUTED)
    return y-42

# PAGE 1
y=748
y=heading('Charge equilibration on Cerebras',y,26)
y=para('Data ownership and communication in a QEq solver',y,size=13,leading=16,color=colors.black,after=10)
y=para('We implement charge equilibration as two PCG solves on a PE rectangle. Each PE owns complete matrix rows and the matching vector entries. Our measured communication variants replicate both full vectors; consumer-specific delivery remains a proposed extension. We have measured local implementation improvements. Comparison against a mature external implementation remains incomplete.',y)
y=heading('1 The chemistry problem and the matrix',y-3)
y=para('Charge equilibration (QEq) assigns a partial charge q<sub>i</sub> to each atom while preserving the total charge Q. These charges enter electrostatic energies and forces and are recalculated as atoms move. Electronegativity χ<sub>i</sub> favors charge transfer; hardness and shielded interactions penalize it. We use the established ReaxFF/QEq model [1], with Q = 0.',y)
y=equation(y)
y=para('The two right-hand sides (RHS) use the same H. Row i describes how atom i couples to all atomic charges: H<sub>ii</sub> is the self term and H<sub>ij</sub> is a shielded, tapered electrostatic coupling. The exported cutoff is 10 Å. Missing interactions give zero entries. This graph describes QEq electrostatics, not a chemical bond list.',y)
y=pipeline(y)
y=note('Figure 1. Host preparation produces a fixed QEq system. The device solves for s and t and reconstructs q. The timings in this report cover the device solver region, not a complete molecular-dynamics step.',y)
y=table([
    ['Object','Meaning and implementation role'],
    ['H, χ and Q','H is 105 × 105; χ has 105 entries; Q is a scalar. H and χ are fixed during one solve.'],
    ['s and t','Auxiliary solutions of Hs = −χ and Ht = 1. They are combined to obtain the physical charges q.'],
    ['p, v, r and z','For each RHS: search direction p; product v = Hp; residual r; preconditioned residual z = M⁻¹r.'],
    ['M and solver scalars','Jacobi preconditioner M = diag(H). Each RHS has its own α, β, residual norm and active state.']
], [95,429],y,size=10.4,leading=12.6)
y=para('PCG here means preconditioned conjugate gradient. The implementation requires H to be symmetric positive definite and checks that condition on the host. The two RHS share matrix/index loads, while their scalar recurrences and stopping states remain independent. This is two fused PCG streams, rather than block CG.',y,size=10.6,leading=13.5)
safe(y,1);footer(1)

# PAGE 2
y=748
y=heading('2 What each PE owns and exchanges',y,22)
y=para('Rows are assigned in the original atom-ID order. R1 places one row on each of 105 PEs in a 15 × 7 rectangle. R3 places three consecutive rows on each of 35 PEs in a 7 × 5 rectangle. For row i, owner rank = floor(i/R) and local row = i mod R; rank k maps to (k mod W, floor(k/W)), with width W.',y)
y=para('A PE stores the coefficients and column indices of its rows, the diagonal, and its own entries of both solver states. To form v<sub>i</sub> = Σ<sub>j</sub>H<sub>ij</sub>p<sub>j</sub>, it needs p<sub>j</sub> wherever its rows have a nonzero column j. It produces only its owned entries of v. Matrix coefficients remain local during these products.',y)
y=toy(y)
y=note('Figure 2. An illustrative six-atom pattern with two rows per PE; it is not a measured CHO105 submatrix. Vj is the pair ((Hpˢ)j, (Hpᵗ)j). Locality is determined by ownership, not by distance on the physical mesh.',y)
y=table([
    ['Path','What happens during the vector exchange','State after exchange'],
    ['Measured control','Each PE zero-fills 210 FP32 slots, inserts its 2R owned values, then calls the SDK example-library ADD AllReduce. Unique ownership makes the sum a full-vector gather.','All 105 pairs on every PE.'],
    ['Measured custom exact routes','On the 15 × 7 mesh, owner pairs propagate through 14 horizontal and six vertical row-block stages. Co-packing replaces two 15-word RHS transfers per direction with one 30-word transfer. Scalar reductions still use AllReduce.','The same 105 pairs on every PE.'],
    ['Proposed selective halo','Send each owned pair only to PEs whose rows use it; retain local entries. Routes and packing would follow the dependency graph.','Only local and required remote pairs. No validated speed result yet.']
],[103,307,114],y,size=9.9,leading=11.8)
y=para('In the toy example, PE 0 needs remote pairs P2 and P3. Both measured full-vector approaches also give it the unused P4 and P5. For CHO105, full replication occupies 840 bytes of vector payload per PE, before other buffers and solver state. “Exact” denotes owner-value propagation; it does not mean consumer-only delivery.',y,size=10.6,leading=13.2)
y=para('A continuing PCG update also reduces pᵀHp, rᵀr and rᵀz, with error flags, and checks the updated direction collectively. Residual refreshes require extra products. Thus changing the vector exchange does not remove global scalar communication. Appendix B gives the complete workload.',y,size=10.6,leading=13.2)
safe(y,2);footer(2)

# PAGE 3
y=748
y=heading('3 Current measurements and open questions',y,22)
y=para('All numbers below are Fabric Simulator cycles for CHO105 frame zero in FP32. Whole-solver intervals include on-device numerical checks and recording; compilation, host transfers, matrix construction and schedule preparation are excluded. Two identical captures establish deterministic repeatability, not a hardware performance distribution.',y)
y=results_chart(y)
y=para('At common rtol = 5 × 10<super>−6</super>, R1 takes 832,521 cycles and R3 takes 988,488; both finish in 46 updates and pass the same chemistry criteria. Two-slot loop unrolling reduces R3 latency by 6.38% to 925,451 cycles. This remains 11.16% above the earlier matched R1 result, with one third as many compute PEs. The unrolled R3 comparison to R1 is historical, not a fresh interleaved trial.',y,size=10.8,leading=13.7)
y=note('Figure 3. Common-accuracy whole-solver results. R1 versus R3 changes PE count, rectangle shape, local work and reduction grouping together. Lower PE count alone is not a throughput or energy measurement.',y)
y=table([
    ['Separate controlled test','Baseline → candidate cycles','Supported conclusion'],
    ['Vector and scalar buffer clearing','1,196,301 → 781,717','34.66% lower latency in the earlier 43-update configuration.'],
    ['Optimized control versus older exact route','781,717 → 822,868','The tested exact route is 5.26% slower than its matched control.'],
    ['R3 two-slot loop unrolling','988,488 → 925,451','6.38% lower latency; all 22 non-timing output fields unchanged bitwise.']
],[160,153,211],y,size=10,leading=12.1)
y=para('These gains use different baselines and must not be compounded. Buffer clearing and loop unrolling are standard implementation optimizations. The current evidence does not establish a new PCG algorithm, a general SpMV advantage or an application-level speedup over a mature external implementation.',y,size=10.8,leading=13.7)
y=heading('What the profiling tells us',y-1,14)
y=para('A focused R3 probe puts the local SpMV row loop at a mean 28.78% of PE-local instrumented time, with 2.66% timing overhead. This interval includes loads, indexing and loop control; vector exchange is outside it. The remaining fraction includes other work and waiting. A broader profiler perturbed runtime by about 19%, so it does not support a precise whole-solver phase breakdown.',y,size=10.7,leading=13.5)
y=heading('The next comparison should address the missing evidence',y-1,14)
y=para('First, complete numerical qualification of the SDK hypersparse SpMV baseline [2]; its adapted source compiles, but no validated product or timing exists yet. Compare equal H and two-vector work, including redistribution needed by PCG. Then use larger genuine QEq systems to test balanced row blocks, consumer-specific exchange and local/remote overlap. Report time to accepted charge accuracy, including setup and changing-frame costs.',y,size=10.7,leading=13.5)
safe(y,3);footer(3)

# PAGE 4
y=748
y=heading('Appendix A The actual matrix and its partition',y,22)
y=para('The input is an exact LAMMPS ReaxFF/QEq export for a 105-atom CHO system: 60 H, 25 C and 20 O atoms in a periodic 25 Å cubic cell. Sixteen consecutive frames are available. We measure frame zero; the stored neighbor structure is the union over all sixteen frames.',y)
y=matrix_figure(y)
y=note('Figure A1. Actual frame-zero structure from the preserved Hessian; values are omitted. There are 4,239 numerical nonzeros including 105 diagonals, or 38.45% of 11,025 entries. The histogram counts rows in each degree bin.',y)
y=para('The device uses a fixed-width ELL representation: a separate diagonal plus capacity for 66 off-diagonal FP32 values and uint32 column indices per row, with an explicit row length. Across all rows, 4,148 active union slots are traversed; 14 of them have value zero in frame zero. Capacity, union slots and current nonzeros are different counts.',y,size=10.7,leading=13.5)
y=table([
    ['Frame-zero ownership','R1 original order','R3 original order','R3 after RCM'],
    ['Rows per PE / compute PEs','1 / 105','3 / 35','3 / 35'],
    ['Remote input indices per PE mean / max','39.37 / 65','46.94 / 84','47.57 / 72'],
    ['Distinct remote owner PEs mean / max','39.37 / 65','19.43 / 32','18.97 / 27'],
    ['Total remote input copies required','4,134','1,643','1,665']
],[233,97,97,97],y,size=9.7,leading=11.9)
y=para('These are graph counts for one vector, not measured messages, routed words or cycles. A remote index is counted once per destination PE, even if several local rows use it. RCM means symmetric reverse Cuthill-McKee ordering. It reduces the worst R3 input demand here but raises the total demand; a narrower matrix band alone cannot select the faster implementation. RCM has only been evaluated offline.',y,size=10.6,leading=13.2)
y=para('Multiple rows per PE are already supported in the R3 experiment. Only 289 of the 4,239 nonzeros then use locally owned input entries (6.82%). This local portion is the candidate work to overlap with remote-vector transfer. The fraction is a count of coefficients, not a time share or an overlap speedup bound.',y,size=10.6,leading=13.2)
y=note('Scope. CHO105 is small and relatively dense. Its sixteen frames are not sixteen independent systems. Larger N is not currently supported by simply enlarging the rectangle; storage, routing, per-PE memory and preparation costs must also be redesigned and validated.',y)
safe(y,4);footer(4,True)

# PAGE 5
y=748
y=heading('Appendix B Solver workload and validation',y,22)
y=para('For each RHS, a continuing update follows the sequence below. The two RHS use the same H traversal and exchange their values together; local recurrences and stopping decisions remain separate. Global reductions include nonfinite flags so failures are detected collectively.',y)
y=table([
    ['Step','Local computation','Communication'],
    ['1 Form the product','v = Hp over owned rows','Exchange p values for both RHS.'],
    ['2 Update the solution','α = (rᵀz)/(pᵀv); x ← x + αp; r ← r − αv','Reduce pᵀv and rᵀr, including flags.'],
    ['3 Update the direction','z = M⁻¹r; β = (rᵀz)<sub>new</sub>/(rᵀz)<sub>old</sub>; p ← z + βp','Reduce new rᵀz and direction-error flags.'],
    ['Refresh and finish','Recompute r = b − Hx; reconstruct q from s and t','Extra vector exchanges, fresh products and final scalar reductions.']
],[95,253,176],y,size=10,leading=12)
y=para('Here x denotes s or t. The 46-update configuration executes 55 full-vector exchanges, 55 dual-RHS SpMVs and 193 scalar-collective calls inside the solver. This includes initialization, refresh and final checks, and excludes the preceding timestamp synchronization. Counts specify software work, not measured link traffic.',y,size=10.5,leading=13)
y=heading('Accuracy is checked on the reconstructed charges',y,14)
y=para('The independent reference is a dense FP64 bordered-KKT solve of the exact FP32-rounded device problem. Exported LAMMPS charges provide another comparison; an ordered FP32 host PCG reference checks the device recurrences. These are correctness references, not CPU performance baselines. R1 and R3 each match their own reduction grouping.',y,size=10.5,leading=13)
y=table([
    ['Acceptance quantity','Limit','Acceptance quantity','Limit'],
    ['Max charge error vs FP64 KKT','10⁻⁴ e','Max charge error vs LAMMPS','10⁻⁴ e'],
    ['Total-charge error','2 × 10⁻⁵ e','Stationarity infinity norm','5 × 10⁻⁴'],
    ['Scaled stationarity error','5 × 10⁻⁶','QEq energy error','2 × 10⁻⁴ eV'],
    ['Dipole error norm','5 × 10⁻⁴ eÅ','PCG relative / absolute tolerance','5 × 10⁻⁶ / 10⁻⁷']
],[180,82,180,82],y,size=9.4,leading=11.2)
y=note('Stationarity is Hq + χ + λ1. Its scaled error divides the infinity norm by ‖H‖∞‖q‖∞ + ‖χ‖∞ + |λ|; neutrality is checked separately. R1 and R3 obtain 1.9303 × 10⁻⁶ and 1.8379 × 10⁻⁶, respectively. “Energy” here is the QEq quadratic energy.',y)
y=heading('Relation to existing work',y,14)
y=para('QEq and parallel treatment of its two auxiliary systems are established [1]. The SDK hypersparse kernel distributes matrix blocks and vectors in two dimensions [2], unlike our whole-row control built around SDK AllReduce. Standard distributed SpMV already separates local and remote contributions [3]. Wafer-scale collective work studies Reduce and AllReduce algorithms and models [4]. Our present contribution is an application-specific implementation and controlled case study; broader algorithmic novelty remains an open research question.',y,size=10.3,leading=12.6)
y=heading('Separate BiCGStab experiment',y,13)
y=para('A separate experiment integrated a scalar AllReduce adapter built from SDK collectives_2d primitives into the SDK BiCGStab example. Its helper column accommodates communication resources that did not fit the retained compute-PE queue allocation. This experiment is separate from the QEq vector exchanges and supplies no QEq measurements.',y,size=10.2,leading=12.4)
y=note('[1] <link href="https://docs.lammps.org/fix_qeq_reaxff.html" color="#336B94">LAMMPS fix qeq/reaxff</link>.  [2] <link href="https://github.com/Cerebras/sdk-examples/tree/rel-sdk-2.10.0/benchmarks/spmv-hypersparse" color="#336B94">Cerebras SDK 2.10 hypersparse SpMV</link>.<br/>[3] <link href="https://petsc.org/release/src/mat/impls/aij/mpi/mpiaij.c.html" color="#336B94">PETSc MatMult_MPIAIJ</link>.  [4] <link href="https://doi.org/10.1145/3625549.3658693" color="#336B94">Luczynski et al. Near-Optimal Wafer-Scale Reduce HPDC 2024</link>.',y)
safe(y,5);footer(5,True)
c.save()

qa={
 'input_payload_sha256':hashlib.sha256((DATA/'arrays.npz').read_bytes()).hexdigest(),
 'frame_zero_nnz':int(np.count_nonzero(H)), 'frame_zero_density':float(np.count_nonzero(H)/H.size),
 'degree_mean':float(DEG.mean()), 'degree_max':int(DEG.max()),
 'buffer_clear_reduction_pct':100*(1196301-781717)/1196301,
 'exact_slower_pct':100*(822868-781717)/781717,
 'unroll_reduction_pct':100*(988488-925451)/988488,
 'unrolled_vs_historical_r1_pct':100*(925451-832521)/832521,
 'main_pages':3,'appendix_pages':2,'pdf':str(PDF),
 'claim_scope':'Preserved Fabric Simulator evidence only; no new runtime or remote work.'}
(QA/'build_checks.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
print(json.dumps(qa,indent=2))
