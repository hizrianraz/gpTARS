"""Rebuild the MK1 sheet set with Python 3.10+ and ReportLab 4+.
All diagrams use positions, dimensions, arithmetic and the published review tables.
No mesh, proprietary typeface, external image, service or device is needed.
"""
from pathlib import Path
from math import hypot, sin, cos, atan2, acos, degrees
import csv
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import landscape, A3
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth

D = Path(__file__).resolve().parent
ROOT = D.parent
W,H = landscape(A3)
def rows(path):
    with (ROOT/path).open(encoding='utf8') as f:
        return list(csv.DictReader(f))
parts = rows('data/placement.csv')
boxes = {int(p['id'][1:]):tuple(float(p[t+'_mm']) for t in ('x','y','z','width','height','depth')) for p in parts}
test = rows('controls/glide.csv')
bom = rows('electrical/hardware.csv')
ink,blue,dim,rule,pale,light,white,hot,peach,teal = '#102947','#004EDF','#415D76','#B9CDE3','#EBF4FF','#F5F9FD','#FFFFFF','#A53A1A','#FFEBDD','#007768'
N,B,M='Helvetica','Helvetica-Bold','Courier'
book=Canvas(str(D/'gpTARS-MK1-C03-Blueprint.pdf'),pagesize=(W,H),pageCompression=1,invariant=1)
book.setTitle('gpTARS MK1   /   C03 engineering blueprint')
book.setSubject('Digital design review   /   Mechanical, electrical, control and validation sheets')
book.setAuthor('gpTARS contributors')
def txt(x,y,s,size=12,f=N,col=ink,align='l',maxw=None):
    s=str(s)
    if maxw: size=min(size,maxw/max(.01,stringWidth(s,f,1)))
    assert size>=8.25,(book.getPageNumber(),s,size)
    w=stringWidth(s,f,size)
    x-=w*dict(l=0,c=.5,r=1)[align]
    assert x>0 and x+w<W and 0<y<H,(s,x,w,y)
    book.setFillColor(HexColor(col))
    book.setFont(f,size)
    book.drawString(x,H-y,s)
def stroke(c,l,d=False):
    book.setLineWidth(l)
    book.setStrokeColor(HexColor(c or white))
    book.setDash([5,3] if d else [])
def line(x,y,x2,y2,c=rule,l=.9,d=False):
    stroke(c,l,d)
    book.line(x,H-y,x2,H-y2)
def rect(x,y,w,h,bg=None,c=None,l=.9,d=False):
    stroke(c,l,d)
    book.setFillColor(HexColor(bg or white))
    book.rect(x,H-y-h,w,h,stroke=bool(c),fill=bool(bg))
def ring(x,y,r,bg=None,c=blue,l=1):
    stroke(c,l)
    book.setFillColor(HexColor(bg or white))
    book.circle(x,H-y,r,stroke=bool(c),fill=bool(bg))
def poly(points,bg,c=None,l=1):
    stroke(c,l)
    book.setFillColor(HexColor(bg))
    p=book.beginPath()
    p.moveTo(points[0][0],H-points[0][1])
    for a,b in points[1:]: p.lineTo(a,H-b)
    p.close()
    book.drawPath(p,stroke=bool(c),fill=1)
def arrow(x,y,u,v,c=blue):
    line(x,y,u,v,c,1.4)
    a=atan2(v-y,u-x)
    poly([(u,v)]+[(u-7*cos(a+k),v-7*sin(a+k)) for k in (-.46,.46)],c)
def hdim(x,u,y,s,extension=None):
    if extension is not None:
        for a in (x,u): line(a,extension,a,y+5,dim,.55)
    line(x,y,u,y,blue,.85)
    for a in (x,u):line(a-3,y+4,a+3,y-4,blue,1.2)
    txt((x+u)/2,y-6,s,11,B,blue,'c')
def vdim(y,v,x,s,ext):
    for b in (y,v):line(ext,b,x,b,dim,.6)
    line(x,y,x,v,blue)
    for b in (y,v):line(x-4,b+3,x+4,b-3,blue,1.2)
    book.saveState()
    book.translate(x-6,H-(y+v)/2)
    book.rotate(90)
    book.setFont(B,11)
    book.setFillColor(HexColor(blue))
    book.drawCentredString(0,0,s)
    book.restoreState()
def block(x,y,w,s,sz=13,step=18,col=ink,f=N):
    buf=''
    for word in s.split()+[None]:
        if word is None or stringWidth((buf+' '+word).strip(),f,sz)>w:
            txt(x,y,buf,sz,f,col)
            y+=step
            buf=''
        if word:buf=(buf+' '+word).strip()
    return y
def note(x,y,w,title,s,col=blue):
    line(x,y,x+w,y,rule)
    txt(x,y+22,title,13,B,col)
    return block(x,y+44,w,s,12.5,17,ink)
def grid(x,y,w,h,dx=25):
    rect(x,y,w,h,light)
    for i in range(1,int(w/dx)+1):line(x+i*dx,y,x+i*dx,y+h,'#E0ECF8',.4)
    for i in range(1,int(h/dx)+1):line(x,y+i*dx,x+w,y+i*dx,'#E0ECF8',.4)
def head(idx,title,sub,code):
    assert book.getPageNumber()==idx
    book.bookmarkPage(code)
    book.addOutlineEntry(title,code,level=0)
    txt(40,39,'gpTARS',20,B,blue)
    txt(147,38,'MK1    /    C03                           ENGINEERING   +   INTEGRATION',11,M,dim)
    txt(1150,38,code,13,M,blue,'r')
    line(40,53,1150,53,ink,1.4)
    txt(40,94,title,31,B)
    txt(40,119,sub,13,N,dim)
    line(40,136,1150,136,rule)
def end(s):
    txt(40,774,s,11,N,dim,maxw=1100)
    line(40,791,1150,791,ink,1.3)
    txt(40,814,'MK1    /    C03     +     J01-D         30 DEC 2026         mm unless marked         DO NOT SCALE',10.5,M,dim)
    txt(818,814,'DESIGN REVIEW    /    FABRICATION HOLD',11,B,hot)
    txt(1150,814,'%02d   /   20'%book.getPageNumber(),11.5,M,ink,'r')
    book.showPage()
def table(x,y,widths,labels,data,rh=24,sz=11,mono=(),right=(),active=()):
    w=sum(widths)
    assert x+w<=1151 and y+25+rh*len(data)<761,(book.getPageNumber(),x+w,y+25+rh*len(data))
    rect(x,y,w,25,ink)
    def cells(yy,items,header=False):
        a=x
        assert len(widths)==len(items)
        for j,(v,ww) in enumerate(zip(items,widths)):
            color=white if header else blue if j in active else ink
            font=B if header or j in active else M if j in mono else N
            txt(a+ww-8 if j in right else a+8,yy,v,10.5 if header else sz,font,color,'r' if j in right else 'l',ww-15)
            a+=ww
    cells(y+16.5,labels,True)
    y+=25
    for n,row in enumerate(data):
        if n%2==0:rect(x,y,w,rh,light)
        cells(y+rh/2+sz*.32,row)
        line(x,y+rh,x+w,y+rh,rule,.45)
        y+=rh
    return y
def sub(x,y,s): txt(x,y,s,11.5,B,blue)
def body(cx,b,s,outer=True):
    for n,mid,w in [(5,-88.90,64.1),(11,0,109.10),(17,88.90,64.1)]:
        a=cx+(mid-w/2)*s
        rect(a,b-253*s,w*s,249*s,white,ink,1.4)
        rect(a,b-3.55*s,w*s,3.55*s,ink)
        if outer:
            rect(a+4,b-250*s,w*s-8,242*s,None,rule)
            if n!=11:
                for xx in [a+9,a+w*s-9]:
                    for yy in [b-243*s,b-12*s]:ring(xx,yy,2,white,dim,.7)
    if outer:
        x,y,z,w,h,d=boxes[35]
        rect(cx+(x-w/2)*s,b-(y+h/2)*s,w*s,h*s,ink,blue)
        txt(cx+x*s,b-y*s-4,'03',23,B,white,'c')
        txt(cx+x*s,b-y*s+17,'CONSOLE',10,M,'#B6DCFF','c')
        ring(cx,b-109*s,7*s,white,blue,1.8)
        ring(cx,b-109*s,4*s,ink,ink)
        txt(cx-88.9*s,b-112*s,'gpTARS',14,B,blue,'c')
        for q in range(7):
            line(cx-101*s,b-(43+q*3)*s,cx-77*s,b-(43+q*3)*s,dim,1.1)
        for q in range(5):
            line(cx+81*s,b-(126+q*3)*s,cx+97*s,b-(126+q*3)*s,dim,1.1)
def box(i,x,y,k,view=0,c=blue,bg=pale,label=True,dash=False):
    a,b,z,w,h,d=boxes[i]
    if view==1:a,w=z,d
    if view==2:b,h=z,d
    u,v=x+a*k,y-b*k
    rect(u-k*w/2,v-k*h/2,k*w,k*h,bg,c,1,dash)
    if label:txt(u,v+3,'P%02d'%i,10,B,c,'c')
def call(x,y,a,b,label,right=True):
    ring(x,y,2.6,blue,blue)
    k=1 if right else -1
    line(x,y,a-12*k,b,blue,.85)
    line(a-12*k,b,a,b,blue,.85)
    txt(a+5*k,b+4,label,11,B,ink,'l' if right else 'r')
def station(x,y,w,a,b,c=blue):
    rect(x,y,w,59,pale if c==blue else light,c)
    txt(x+w/2,y+23,a,13,B,c,'c',w-16)
    txt(x+w/2,y+42,b,11,N,ink,'c',w-16)
def series(y,values):
    for i,(a,b) in enumerate(values):
        x=40+288*i
        station(x,y,246,a,b)
        if i<3:arrow(x+247,y+30,x+285,y+30)

head(1,'C03   /   MK1 engineering blueprint','Three fixed soles, four driven axes and a separate local voice computer. This set describes the digital assembly and its unresolved interfaces.','GA-00')
grid(40,159,585,577)
body(332,661,1.75)
hdim(332-125.11*1.75,332+125.11*1.75,696,'250.220 overall')
txt(60,184,'FRONT   /   SCHEMATIC',11,M,dim)
txt(601,716,'+Z OUT',11,M,dim,'r')
txt(668,189,'66',39,B,blue)
txt(753,186,'component groups',19,B)
block(670,221,470,'The camera occupies the central opening below Console 03. The pack, management board and loom remain in the full layout for fit review. The first bench configuration uses external power.',14,20)
sub(670,343,'SHEET INDEX')
for n,(a,b) in enumerate([('02 - 03','General dimensions and equipment zones'),('04 - 05','Optics, service access and right pod'),('06 - 07','Linkage and external joint gauge'),('08 - 10','Power, signals, local AI and control'),('11','Gait, slip and drive-loss results'),('12 - 14','Neutral positions for P01 through P66'),('15 - 19','Hardware, fixture and workshop schedules'),('20','Verification sequence and evidence')]):
    y=360+n*31
    line(670,y,1150,y)
    txt(670,y+21,a,12,M,blue)
    txt(773,y+21,b,13,B)
note(670,638,480,'Release decision   /   HOLD','The battery and switch volumes intersect. Every long Glide run crossed the slip limit. Resolve fit, support and load assumptions before considering any physical trial.',hot)
end('All views are original schematics of reference envelopes. Full exterior views use opaque white. The translucent white material study and cobalt identity remain recorded separately.')

head(2,'Neutral envelope and datums','Use the display side to identify left and right. The printed dimensions govern this concept review. No manufacturing tolerance is implied.','GA-01')
grid(40,151,705,595)
s=1.76; cx=325; b=664
body(cx,b,s)
for xx in [-88.9,0,88.9]:
    line(cx+s*xx,196,cx+s*xx,676,dim,.55,True)
for x in [-125.11,114.9]:
    rect(cx+x*s,b-235.16*s,10.21*s,44.38*s,pale,blue)
line(74,b-212.97*s,721,b-212.97*s,blue,.7,True)
hdim(cx-125.11*s,cx+125.11*s,192,'250.220   /   width')
vdim(b-254.171*s,b, 70,'254.171   /   height',cx-122*s)
hdim(cx-88.9*s,cx+88.9*s,704,'177.800   /   outer centres',b+3)
xx=651
rect(xx-34.25*s,b-253*s,67.3*s,249*s,white,ink,1.2)
rect(xx-32.45*s,b-3.55*s,64.90*s,3.55*s,ink)
box(35,xx,b,s,1,label=False)
box(36,xx,b,s,1,c=teal,bg='#DDFAF3',label=False)
ring(xx,b-212.97*s,16,white,blue,1.2)
ring(xx,b-212.97*s,3,blue)
hdim(xx-34.25*s,xx+35.3*s,704,'69.550',b+4)
txt(312,731,'X-Y    /    FRONT',10,M,dim,'c')
txt(xx,731,'Z-Y    /    SIDE',10,M,dim,'c')
sub(777,177,'A   /   NEUTRAL FIXED SOLES')
block(777,202,370,'Y = 0 is the nominal floor. The lowest model face is at +0.005. The outer pad is 64.10 wide, the centre pad is 109.10. Each is 64.90 deep and 3.55 high including the bond.')
note(777,299,372,'B   /   Centre plane','X = 0 lies on the camera centreline. Pod centres lie at X = -88.90, 0 and +88.90. Facing the display, +X runs right and +Y runs up.')
note(777,425,372,'C   /   Pivot plane','Z = 0 passes through both swing axes at Y = 212.97. Positive Z points toward the viewer. Frontmost Z = 35.30. Rearmost Z = -34.25.')
note(777,553,372,'Clearance to recheck','Adjacent side panels have 1.400 nominal X separation. The adjacent gasket limits leave 1.214. Subtract play, panel bow, assembly variation and loaded roll before accepting any gap.',hot)
end('Reference box limits include outboard bearing details and optical projection. Front panel rectangles and opening symbols are schematic. Use sheets 12-14 for numerical extents.')


head(3,'Equipment zones','Front projection in the neutral frame. Each coloured outline represents an axis-aligned reservation. Boxes can overlap in depth.','GA-02')
for col,(title,group) in enumerate([('A   /   DRIVES AND GUIDES',[20,28,19,27,21,29,22,30,23,31]),('B   /   COMPUTE, AUDIO AND PACK',[35,36,39,55,54,52,53,56])]):
    x=40+565*col
    sub(x,165,title)
    grid(x,180,545,480)
    cx=x+272
    body(cx,629,1.61,False)
    for i in group:
        special=i in [23,31,53,36]
        narrow=i in [20,28,22,30,56]
        box(i,cx,629,1.61,c=teal if special else blue,bg='#E1F9F6' if special else pale,label=not narrow and i!=52)
    if col==0:
        call(cx-193,286,x+53,236,'P20',False)
        call(cx-61,255,x+172,215,'P22',False)
        call(cx+61,255,x+388,215,'P30')
        call(cx+193,286,x+486,236,'P28')
    else:
        call(cx+190,423,x+490,386,'P56')
        txt(cx+143,507,'P52',10,B,blue,'c')
    block(x,690,537,[
        'P19 / P27 swing the outer pods. P21 / P29 act through cranks and links to lift the shafts in P22 / P30. The four original drive volumes need a cradle and harness redesign.',
        'P35 and P36 share the central face. P39 occupies the lower centre, with P55 at left and P54 at right. P52 and P53 are full-layout options. Their volumes conflict.'
    ][col],13,18)
end('Each group is located by its own box centre. The centre of a group can lie in free space. Retrieve motion families and BOM references on sheets 12-14.')

head(4,'Console 03 and camera placement','P36 occupies the existing opening below the display. The front pupil centreline is X = 0, Y = 109.00. The optical direction is +Z.','IN-01')
grid(40,154,665,435)
x=222; y=803; k=2.47
for n in [35,36]:box(n,x,y,k,c=blue if n==35 else teal,bg=white,label=False)


cy=y-109*k
ring(x,cy,13,white,teal,1.6)
ring(x,cy,5,teal,teal)
line(x,181,x,578,dim,.7,True)
txt(x+12,340,'P35',16,B,blue,'c')
txt(x+12,363,'81.00 x 122.00',11,M,ink,'c')
call(x+32,cy,331,cy,'P36')
hdim(x-35.7*k,x+45.3*k,183,'81.00')
vdim(y-125.6*k,y-120.5*k,90,'5.10',x-35.7*k)
line(x-35.7*k,y-120.5*k,x-12.5*k,y-120.5*k,dim,.6)
zz=465
for n in [35,36]:box(n,zz,y,k,1,c=teal if n==36 else blue,bg=white,label=False)
line(zz+33.12*k,175,zz+33.12*k,575,dim,.75,True)
arrow(zz+35.3*k,cy,661,cy,teal)
txt(661,cy-11,'+Z',11,B,teal,'r')
call(zz+34.401*k,294,601,264,'34.401')
call(zz+35.3*k,cy-12,601,472,'35.300')
txt(61,576,'FRONT   /   XY',11,M,dim)
txt(446,576,'DEPTH   /   ZY',11,M,dim)
sub(735,178,'CENTRES AND SERVICE RESERVES')
note(735,193,414,'01    Panel and bezel','The P35 box is centred at X +4.80, Y 186.60. The camera top ends at 120.50 and panel bottom starts at 125.60. The 5.10 vertical separation excludes fasteners and cable exits.')
note(735,327,414,'02    One lens opening','P36 occupies 25 x 23 x 19.30. Its front limit sits 2.18 beyond the P07 cover box. Five sampled sightlines reached the lens. Check the full image cone, seal, reflection, shutter and bezel before any fit decision.')
note(735,463,414,'03    Separate ribbon paths','Reserve DSI for Console 03 and CSI for the OV5647 concept. Confirm both connectors, latch access, bend space and a service loop away from moving hardware. Live vision remains untested.')
table(40,611,[150,220,173,567],['Zone','Original W x H x D','R2 working depth','Open condition'],[
    ('P35   /   DSI','81 x 122 x 10.601','13.40','Preserve Z 34.401. Check the 77.2 x 121 alternative against P07 and P10.'),
    ('P36   /   CSI','25 x 23 x 19.30','19.30 reference','Keep the aperture. Establish lens axis, retention, manual privacy and light isolation.'),
    ('P41   /   cooler','42.53 x 55.32 x 12.44','13.70','42.5 x 63.5 alternative. Separate intake and exhaust. Preserve P40 extraction.')
],29,11.5,active=(0,))
end('The dimensioned depth is the group envelope. It is distinct from focal length, active area, optical centre, sensor location or a guaranteed image field.')

head(5,'Right pod and service routes','The three pack reservations are included for review. Tethered testing excludes the pack, battery management board and pack loom.','IN-02')
grid(40,154,544,457)
y=549
# Front plot uses a local horizontal centre at the pack.
k=1.91; x=195-88.9*k
for i,c in [(52,blue),(53,teal),(18,hot),(60,dim)]:
    box(i,x,y,k,c=c,bg=None if i in [18,60] else white,label=i==53,dash=i in [18,60])
txt(179,404,'P52',11,B,blue,'c')
call(x+64*k,y-68*k,87,383,'P18',False)
call(x+116*k,y-169*k,283,197,'P60')
txt(190,577,'FRONT   /   XY',11,M,dim,'c')
x=442; k=4.35; y=568
for i,c in [(52,blue),(53,teal)]:box(i,x,y,k,1,c,white,False)
rect(x+5*k,y-68.5*k,2*k,23*k,hot)
call(x+6*k,y-57*k,502,307,'2.00')
txt(x-10,y-75*k,'P52',12,B,blue,'c')
call(x+10*k,y-52*k,502,373,'P53')
txt(x,590,'SIDE   /   ZY',11,M,dim,'c')
sub(606,178,'INTERFERENCE REGISTER   /   SELECTED PAIRS')
data=rows('mechanical/interfaces.csv')
conf=[(a,b) for a,b in [(18,52),(52,53),(56,60),(27,60),(7,36),(10,35),(12,39),(6,55)]]
def pair(a,b):
    return next(p for p in data if (p['part_a'],p['part_b'])==('P%02d'%a,'P%02d'%b))
table(606,196,[120,140,145,139],['Groups','Screen','Proxy mm³','Physical'],[
    ('P%02d / P%02d'%(a,b),pair(a,b)['static_review'],'%.3f'%float(pair(a,b)['overlap_0125_mm3']),'OPEN') for a,b in conf
],29,12,active=(0,),mono=(2,))
block(606,490,534,'The red band spans Z = 5 to 7. It shows the overlap of two bounding boxes. The table reports a separate volume estimate on the 0.125 mm model screen. These figures rank review work. They cannot set a physical machining allowance.',13,18)
note(40,631,535,'Power and contact sensing','Keep P18 actuation independent of the pack envelope. Separate P52 from P53, reserve insulation and service clearance, then recheck P60 at the audio disconnect and the moving drive.',hot)
note(606,631,544,'Audio and mass balance','Verify P54 microphone ports, P55 vibration isolation and a physical P56 disconnect. Weigh retained parts and attribute each once to its moving group before repeating the long runs.')
end('P18 and P60 use dashed extents. The side view enlarges P52 and P53 only. All static and moving pair dispositions remain in mechanical/interfaces.csv.')


head(6,'Lift crank and swing axis','Projection onto the Z-Y plane at neutral. The pivot rises with the shaft. A separate swing drive rotates the outer pod around X.','ME-01')
grid(40,155,506,595)
x=245; y=624; k=6
a=x-17.55*k; b=x+5.45*k; u=y-57.2*k
line(x,209,x,697,dim,.7,True)
line(66,u,500,u,dim,.7,True)
line(a,y,b,y,blue,11)
line(b,y,x,u,teal,7)
for i,j in [(a,y),(b,y),(x,u)]:
    ring(i,j,10,white,ink,1.8)
    ring(i,j,3,blue)
hdim(a,b,687,'23.00 radius',y+10)
vdim(u,y,72,'57.20 rise at neutral',a)
call(x,u,353,235,'P23 / P31   shaft')
call((x+b)/2,(y+u)/2,355,421,'P25 / P33   link')
call(a,y,164,578,'Drive axis')
call(b,y,359,598,'Crank pin')
txt(64,183,'+Y   /   UP',11,M,dim)
arrow(402,700,498,700)
txt(450,689,'+Z',11,B,blue,'c')
sub(578,176,'PIVOT LAW   /   DIMENSIONS IN mm')
block(578,203,562,'For shaft lift q, the upper eye is at (Y, Z) = (212.97 + q, 0). The crank root is (155.77, -17.55). Its pin follows (155.77 + 23 sin b, -17.55 + 23 cos b). The rigid link length is 57.459 mm to three decimal places.',13,18)
length=hypot(57.2,5.45)
def linkage(q):
    d=hypot(57.2+q,17.55)
    beta=atan2(57.2+q,17.55)-acos((d*d+23**2-length**2)/(46*d))
    return [f'{q:+.2f}',f'{degrees(beta)+1e-12:.3f}°',f'{155.77+23*sin(beta):.3f}',f'{-17.55+23*cos(beta):.3f}',f'{212.97+q:.3f}']
table(578,287,[91,109,115,115,141],['Lift q','Crank b','Pin Y','Pin Z','Shaft Y'],[linkage(q) for q in [-2.90,-1.98,0,4.35,4.5]],27,11.5,mono=(1,2,3,4),active=(0,))
note(578,475,571,'Crank-to-loom interference','P24 and P32 can cross P58 near -2.379 slide. The provisional -1.98 lower screen reserves 0.10 model surface separation. The worst R3 Glide case left only 0.0726 of slide-coordinate margin.',hot)
note(578,602,571,'Stack and contact model','The crank and link planes sit at absolute X of 43.00 and 47.50. Resolve their 4.50 offset and retention. At 3.75° swing the solver assumes 1.670 corner rise, versus about 1.591 from the tread geometry. Validate loaded pad contact.')
end('The five positions sample linkage closure. They define no drive limits. The independent mechanical check evaluates 741 positions from -2.90 to +4.50.')

head(7,'J01-D   /   passive joint gauge','External fixture study with no drive. X follows the chassis. Local Y = 0 lies on the neutral pin axis, 212.97 above the C03 origin.','ME-02')
grid(40,154,1110,284)
mid=298
fx=lambda v: 585+(v+71)*8.1
fixtures={r['item']:r for r in rows('mechanical/fixture.csv')}
for j in ['B01','B02','B06','B07','J07','J07b','B08','B09','B09b','B10','J03']:
    rec=fixtures[j]
    left,right=[fx(float(rec[q+'_mm'])) for q in ['x0','x1']]
    high=float(rec['z1_mm'])*4.7
    clr=teal if j.startswith('J') else blue
    rect(left,mid-high,right-left,2*high,white,clr,1.3)
    txt((right+left)/2,404,j,11,B,clr,'c')
    line((right+left)/2,mid+high,(right+left)/2,390,clr,.6)
rect(fx(-121),mid-14,810,28,ink)
txt(fx(-71),mid+4,'J08     /     Ø7.996 nominal     /     100 long',12,M,white,'c')
hdim(fx(-98),fx(-43),194,'55.00   /   cheek opening',219)
line(90,298,366,298,dim,.6,True)
line(804,298,1085,298,dim,.6,True)
sub(42,469,'AXIAL STACK   /   PROJECTED, RADIAL SCALE REDUCED')
table(40,487,[217,148,182],['Check','Nominal','Proposed condition'],[
    ('Inner parts between cheeks','54.96','0.04 ± 0.01 end gap'),('Bearing centre spacing','20.00','Differential <= 0.030'),('J07 locator width','7.00','0.04 ± 0.01 relief'),('J07b floating width','7.00','0.30 ± 0.04 relief'),('Matched pin','7.990 - 7.998','Bore minus pin 0.002 - 0.010'),('Seat minus outer ring','Diametral','0.004 - 0.012'),('Assembled web travel','Axial play','0.02 - 0.20 measured')
],28,11.2,active=(0,))
note(621,468,529,'Passage comparison','Compare a 30.00 ± 0.10 slot and bore with the 29.50 control. J01 slot end centres are -3.20 and +4.80. J03 sleeve diameter is 28.48 ± 0.03. Recheck after reversing direction.')
note(621,594,529,'Independent capture required','The guard, holder and base are space reservations. The 0.19 axial allowance depends on independent pin travel. Binding can raise the budget to 0.32. Withhold any trial until support, stops, access and measurement uncertainty are resolved.',hot)
end('Axial sketch omits retaining lips, cage and walls for clarity. Review the full 56-body gauge in analysis/joint.scad and the 58 proposed limits in mechanical/metrology.csv.')

head(8,'Power separation and signal flow','Functional blocks for review only. Independent monitoring and load support remain open. No conductor, protective device or final circuit has been sized.','EL-01')
sub(40,167,'A   /   INDEPENDENT PROTECTION')
series(185,[('Stop, guard and enable','Physical inputs'),('Independent supervisor','Feedback and restart latch'),('Final switching','Monitored interruption'),('Motion branch','Mechanical capture also required')])
sub(40,295,'B   /   PROPOSED DRIVE POWER')
series(311,[('External DC source','Fault and return energy unknown'),('Isolation and protection','Coordinate actual DC ratings'),('Final switching','Same monitored elements as A'),('One guarded drive','XM430-W210-T comparison')])
arrow(739,246,739,308,teal)
sub(40,419,'C   /   RECEIVE-ONLY INSTRUMENTATION')
series(435,[('Contacts, IMU, current','Independent logic supply'),('Pico 2 controller','5 ms host tick proposal'),('One-way isolation','GP4 TX     /     GP5 open'),('Pi 5 and Console 03','Separate compute supply')])
note(40,535,347,'One drive first','The 12 V comparison at 2.3 A stall gives 27.6 W. Four times this is 110.4 W. Neither number bounds short circuits, brake energy or continuous thermal load.')
note(417,535,347,'No shared enable','Only physical controls can request operation. The independent system monitors final feedback. Restoring power or clearing software faults cannot initiate movement.')
note(794,535,356,'Replace placeholders','P45, P46, P48, P49, P51 and P57 are historical volumes. The 6 V regulator cannot serve the 12 V comparison. Keep compute and drive supply paths separate.',hot)
end('Check electrical/power-domains.csv and electrical/verification.csv. Establish support, stopping limits and a reviewed protection design before considering any energized trial.')

head(9,'Control and telemetry allocation','Candidate Pico 2 interfaces. Directions are relative to the controller. Confirm pinout, voltage, partial-power behavior and physical routing before layout.','EL-02')
pin=rows('electrical/controller-io.csv')
table(40,153,[153,86,59,112,355,345],['Signal','GPIO','Pin','Direction','Endpoint or domain','Proposed function'],[[r[c] or '-' for c in list(r)[:6]] for r in pin],22.2,11,active=(0,),mono=(1,2))
end('The detailed I/O schedule adds a verification requirement per signal. A return command path from the Pi is deliberately absent. Physical stop and guard act independently.')

head(10,'Local AI and control authority','Keep the motion controller, operator protection and local conversation stack independent. The Pi receives status. It cannot arm, step, reset or clear a fault.','SW-01')
sub(40,165,'OFFLINE VOICE PROPOSAL    /    ENGLISH + INDONESIAN')
series(181,[('Consent and hard mute','16 kHz mono capture candidate'),('whisper.cpp','Multilingual base candidate'),('llama.cpp on loopback','Qwen2.5 1.5B Instruct Q4_K_M'),('Piper and Console 03','Speech and fixed stage only')])
table(40,275,[123,415,572],['Host state','Entry condition','Exit or inhibition'],[
('OFF','Supported home, healthy inputs, energy removed','Hold plus a new arm edge. Ignore a simultaneous step.'),
('READY','Permission requested. Check feedback and a fresh reply.','Require a separate new step edge. At 3,000 ms the timeout wins.'),
('STEP','Require a fresh planner token and valid response.','Prove completion and supported home before 2,500 ms or fault.'),
('FAULT','Stop or failed prerequisite. Withdraw the request.','Latch causes. Require released controls and a new valid reset to OFF.')
],32,12,active=(0,))
note(40,466,346,'Status transport','24 bytes, little-endian, 115200 8N1. A frame holds GT, version, state, boot ID, sequence, elapsed milliseconds, fault mask and CRC-32. At 20 Hz the link uses 4.17% of its capacity.')
note(418,466,346,'Display priority','Stale status, a motion fault or unknown mute state shows Stopped. Confirmed hard mute shows Muted. With a valid worker, show Standby, Listening, Thinking or Speaking. Stop pending audio on gate loss.')
note(795,466,355,'AI evidence','The support estimator got 7,478 of 7,624 held-out synthetic frames correct. At support changes it got 156 of 201. This diagnostic cannot establish contact. Local voice still needs an offline device benchmark.')
rect(40,663,1110,75,peach)
txt(57,689,'Open timing conflict',14,B,hot)
txt(57,714,'Three Glide cycles take 4.65 s. The proposed STEP deadline is 2.50 s. Define a complete, independently checked return to supported home before mapping any motion.',12,N,ink,maxw=1078)
end('The status format and deadlines describe a desktop proposal. The included simulation has no hardware output. The camera is a layout reservation with no live vision service.')


head(11,'Glide sensitivity and torque loss','R4 analytical model. Nominal mass 1.60646 kg, friction 0.65, 15 ms delay, 1 ms integration and 10 ms sample interval. No measured loads.','VT-01')
sub(40,168,'CUMULATIVE SLIP    /    mm')
sub(642,168,'PEAK SAMPLED EXCURSION AFTER TORQUE LOSS    /    mm')
for col in range(2):
    x=40+602*col
    if col==0:
        cases=[('3 cycles', 'nominal'),('20 cycles','nominal20'),('Loaded +0.45°','loaded_up20'),('Loaded -0.45°','loaded_down20')]
        for i,(label,case) in enumerate(cases):
            y=202+i*63
            txt(x,y+16,label,11.5,B)
            for j,r in enumerate(z for z in test if z['scenario']==case):
                v=float(r['slip_mm'])
                rect(x+118,y+j*18,v*134,13,blue if j==0 else teal)
                txt(x+126+v*134,y+j*18+11,f'{v:.3f}',10.5,M)
        line(x+252,188,x+252,446,hot,1.1,True)
        txt(x+252,460,'1.00 limit',11,B,hot,'c')
        txt(x,490,'Forward',11,B,blue)
        txt(x+78,490,'Reverse',11,B,teal)
        txt(x+201,490,'Slope sign follows forward direction.',11,N,dim)
    else:
        for j,tag in enumerate(['Raise','Swing out','Outer descent','Centre lift','Swing return','Centre descent']):
            a,b=[z for z in test if z['scenario']=='loss'+str(j+1)]
            v=max(float(z['excursion_mm']) for z in [a,b])
            y=206+j*42
            txt(x,y+10,tag,11.5,B)
            txt(x+99,y+10,a['cut_s']+' s',11,M,dim)
            rect(x+166,y-3,v*62,16,hot if j==4 else blue)
            txt(x+175+v*62,y+10,f'{v:.3f}',11,M)
        txt(x,483,'Larger of the two directions at each cut. All 12 loss cases are flagged.',11,N,dim)
table(40,521,[156,156,152,170,176,150,150],['Nominal case','Direction','Travel mm','Peak tilt','Min slide','Slip mm','Result'],[
    (r['cycles']+' cycles',r['direction'],f"{float(r['travel_mm']):+.3f}",f"{float(r['tilt_deg']):.3f}°",f"{float(r['slide_min_mm']):.3f}",f"{float(r['slip_mm']):.3f}",'Slip hold' if r['reasons']=='slip' else 'Within screen') for r in test if r['scenario'] in ('nominal','nominal20')
],27,12,active=(0,))
block(40,690,1102,'Slip integrates force-weighted tangential speed. All six long cases exceed the 1 mm cumulative criterion. The 4.483 mm event measures simulated displacement from the cut frame, with damping and contact still active. Sampling can miss peaks. Physical stopping distance remains unknown.',13,18)
end('Reproduce the 34 synthetic cases with node blueprint/analysis/scenarios.cjs. The original repository demonstration has its own profiles and screening rules.')

for idx,caption in enumerate(('Shell, soles and left drives','Linkage, console and computing','Power, audio and trim')):
    head(12+idx,caption,'Neutral bounding-box centres and spans in mm. Inspect each group by ID. Rounding to 0.01 here serves layout review only.','PL-0'+str(idx+1))
    data=[]
    for r in parts[idx*22:(idx+1)*22]:
        data.append([r['id'],r['group'],r['motion']]+[f'{float(r[q+"_mm"]):.2f}' for q in ['x','y','z','width','height','depth']]+[r['bom_refs'],r['bench_review']])
    table(40,151,[56,228,51,83,81,81,79,75,76,179,121],
          ['ID','Reference group','Move','X','Y','Z','W','H','D','Hardware lines','Disposition'],data,24.6,11.3,mono=(2,3,4,5,6,7,8),right=(3,4,5,6,7,8),active=(0,))
    txt(40,740,'F = central frame     /     L, R = outer pods     /     S = translating shaft     /     C = crank     /     P = pusher link     /     L or R suffix = side',11.5,N,dim)
    end('Disposition refers to the bench review. Excluded or reserved items remain in the complete assembly register. Box centres are not centres of mass.')

def schedule(i,title,code,subhead,recs,keys,widths,labels,foot,rh):
    head(i,title,subhead,code)
    values=[]
    for r in recs:
        data=[r[key] for key in keys]
        data[-1]=data[-1].replace('–','-').replace('≥','>=')
        values.append(data)
    table(40,151,widths,labels,values,rh,11.3,active=(0,))
    end(foot)
for ix in range(2):
    schedule(15+ix,['Voice bench and guarded rig','Chassis and full configuration'][ix],'BM-0'+str(ix+1),
             ['One offline voice bench and one proposed supported axis. Quantities are planning allowances. No component has been released for purchase.',
              'Three additional drives assume one qualified rig drive is reused. The full configuration adds four reservations to the tethered reference.'][ix],
             (bom[:24],bom[24:])[ix],['id','item','qty','unit','order_state','outstanding_evidence'],
             [56,305,42,81,85,541],['ID','Assembly','Qty','Unit','Status','Evidence to close'],
             'HOLD = candidate awaiting evidence. DESIGN = specification open. EXCLUDED = zero active use on the tethered bench. Group mappings are in electrical/hardware.csv.',23.5)
schedule(17,'Control and protection detail','BM-03','Each line expands a parent function. Count shared assemblies once. Selected ratings depend on measured loads and a separate risk review.',
         rows('electrical/additional-hardware.csv'),['id','parent','function','allowance','unit','requirements'],[48,64,245,90,142,521],
         ['ID','Parent','Function','Allowance','Unit','Design review requirement'],'See electrical/additional-hardware.csv for the parent scope and technical disposition. No line supplies a qualified protection or assembly specification.',32)
schedule(18,'Passive fixture schedule','BM-04','Use the J01-D gauge quantities for review. A gauge bearing and an installed robot bearing serve different roles.',
         rows('electrical/passive-fixture.csv'),['id','group','candidate','qty','unit','order_state','review'],[54,114,226,61,73,83,499],
         ['ID','Group','Candidate','Qty','Unit','Status','Required check'],'Do not add these 25 lines to the carried robot mass. Fixture items and C03 components use separate namespaces.',22.5)
schedule(19,'Workshop and inspection equipment','BM-05','External equipment only. Confirm range, uncertainty and calibration before using any instrument to decide a fit.',
         rows('electrical/workshop.csv'),['id','category','tool_or_material','qty','unit','order_state','limitations'],[57,105,236,61,70,88,493],
         ['ID','Category','Item','Qty','Unit','Status','Use limit'],'Tool availability is unverified. The inspection plan must include the instrument, method, expanded uncertainty and acceptance rule.',19.4)
head(20,'Evidence needed before fabrication','The next hardware question is whether one supported, unpowered joint can travel freely and return both pad corners to the datum.','VT-02')
table(40,157,[70,207,392,441],['Gate','Review','Record','Keep the hold if'],[
('01','Fit and access','Actual selected bodies, connector exits and retainers','The P18 / P52, P52 / P53 or moving-loom issues are unresolved.'),
('02','Passive gauge','Reviewed anchoring, guard, support and access plans','Any load path, stored energy or ability to retain the load is unclear.'),
('03','Joint measurement','Pin, seats, gap, backlash, loaded roll and corner return','Uncertainty crosses a proposed limit, or either direction binds.'),
('04','Drive isolation','First-fault, timing, feedback and actual stopping traces','Re-energization is possible or motion outlasts the reviewed limit.'),
('05','Local voice','60 bilingual turns offline, heat, memory, p95 and failures','Mute, cancellation, isolation or performance remains uncertain.'),
('06','Mass reconciliation','Component ledger, centre of gravity and cable forces','The actual full load is represented only by the R4 nominal mass.'),
('07','Model validation','Recalibrated bidirectional trials and losses by phase','Slip, swing return or contact-transfer bounds are unresolved.'),
('08','Integrated review','Final configuration, hazards and independent sign-off','Any required measurement or release decision is absent.')
],36,11.4,active=(0,))
note(40,499,530,'How to reproduce the evidence','Run python3 -B blueprint/check.py in the repository root. The check links the placement, fixture, hardware and interface tables. Node scripts reproduce the numerical cases and train the synthetic support estimator in memory.')
note(606,499,544,'What to record','Use a separate run ID, configuration revision, units, instrument identity, uncertainty and disposition. Keep raw failures and interrupted trials. No physical success is recorded in this edition.')
line(40,656,1150,656)
txt(40,681,'Design lineage',13,B)
block(40,705,1104,'The earlier C03 study adapted TARS-AI Community V3 by Charles-Olivier Dion and contributors (CC BY-NC 4.0). This set uses original analytical diagrams and numerical review tables. The repository excludes source meshes, rendered artwork and font assets. See the mechanical chapter for attribution and the blueprint index for sources.',12.5,17)
end('gpTARS MK1   /   C03    +    J01-D    /    Digital design review          github.com/hizrianraz/gpTARS/tree/main/blueprint')
book.save()
