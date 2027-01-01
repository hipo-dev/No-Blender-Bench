import math
import random
import numpy as np
import cv2

_rng = np.random.default_rng(17)
_fiber = _rng.normal(0, 1, (768, 768)).astype(np.float32)
_fiber = (_fiber * 2.6 + cv2.GaussianBlur(_fiber, (3, 9), 1, sigmaY=3) * 5
          + cv2.resize(_rng.normal(0, 1, (48, 96)).astype(np.float32),
                       (768, 768), interpolation=cv2.INTER_CUBIC) * 1.8)
_grain = _rng.normal(0, .85, (1024, 1024)).astype(np.float32)
_bars = [random.Random(17 + j).choice([1, 1, 2, 3]) for j in range(39)]

def ease(i, a, b):
    t = min(1., max(0., (i-a)/(b-a)))
    return t*t*t*(10+t*(6*t-15))

def motion(i):
    x = -1.32 + 2.29*ease(i, 40, 78)
    lift = .76*(ease(i, 28, 47)-ease(i, 72, 89))
    gap = .84*(1-ease(i, 1, 23)) + .94*ease(i, 94, 114)
    compression = .065*(ease(i, 22, 28)-ease(i, 89, 95))
    t = max(0., (i-95)/24)
    travel = 2.85*(t-.13*(1-math.exp(-t/.13)))
    return x, lift, gap, compression, travel

def scene(i, s):
    x, lift, gap, compression, travel = motion(i)
    s.camera(eye=(3.25,-12,6.25), target=(0,0,1.84), span=5.62)
    s.stage('354552')
    steel = 'aebbc1'
    dark = '253039'
    black = '161f25'
    gold = 'e69926'
    alloy = dict(metal=.78, rough=.27)
    paint = dict(metal=.32, rough=.32)
    def box(p,d,c,b=.012,**kw):
        s.box(p,d,c,bevel=b,**kw)
    def cyl(p,r,h,c,n=16,**kw):
        s.cyl(p,r,h,c,n=n,**kw)
    def rod(a,b,r,c,**kw):
        s.rod(a,b,r,c,n=10,**kw)
    def curve(points,r,c,**kw):
        p = np.array(points)
        t = np.linspace(0,1,17)[:,None]
        q = (1-t)**3*p[0]+3*t*(1-t)**2*p[1]+3*t*t*(1-t)*p[2]+t**3*p[3]
        s.tube(q.tolist(),r,c,n=8,**kw)

    # Slatted pickup skid
    for a in (-1.99,-1.32,-.65):
        box((a,0,.052),(.21,1.66,.104),'a77e55',.009,rough=.78)
        for y in (-.64,0,.64):
            box((a,y,.309),(.205,.26,.41),'ba9166',.009,rough=.76)
        box((a,0,.546),(.21,1.65,.064),'99724c',.006,rough=.8)
    for j in range(7):
        y = (j-3)*.237
        box((-1.32,y,.629),(1.85,.222,.102),
            ['cba77b','c19b70','d2ae81'][j%3],.007,rough=.74)
        for a in (-1.99,-.65):
            cyl((a,y,.6805),.016,.002,'756553',8,metal=.5)

    # Conveyor with a continuous rounded return
    for a in (.36,2.28,4.2):
        for y in (-.73,.73):
            box((a,y,.235),(.132,.132,.37),'546775',**paint)
            cyl((a,y,.031),.108,.062,black,12)
            box((a,y,.418),(.26,.156,.09),steel,**alloy)
        box((a,0,.224),(.105,1.43,.098),'526470',**paint)
    for y in (-.83,.83):
        box((2.47,y,.478),(4.75,.105,.254),'81929a',.022,**alloy)
        box((2.47,y,.425),(4.58,.109,.034),dark,.005,**paint)
        for a in (.25,.47,1.25,2.12,2.35,3.35,4.25):
            s.fastener((a,y+math.copysign(.054,y),.531),
                       (0,math.copysign(1,y),0),.029)
    for a in (.25,4.69):
        rod((a,-.895,.53),(a,.895,.53),.128,dark,**alloy)
        for sign in (-1,1):
            rod((a,sign*.883,.53),(a,sign*.91,.53),.078,steel,**alloy)
            rod((a,sign*.91,.53),(a,sign*.924,.53),.038,dark,**alloy)
    path = []
    for a, start in ((.25,math.pi/2),(4.69,-math.pi/2)):
        for j in range(17):
            u = start+j*math.pi/16
            path.append((a+.15*math.cos(u),.53+.15*math.sin(u)))
    v = [(a,y,z) for a,z in path for y in (-.768,.768)]
    f = []
    for j in range(len(path)):
        k = 2*j
        l = (k+2)%len(v)
        f.extend([(k,k+1,l),(l,k+1,l+1)])
    s.mesh(v,f,'234847',rough=.68,tag=4,smooth=False)
    for j in range(13):
        a = .25+((j*.36+travel)%4.68)
        if a<4.68:
            box((a,0,.6803),(.007,1.526,.0006),'315350',0,rough=.78)
    for sign in (-1,1):
        box((2.47,sign*.754,.588),(4.4,.025,.135),dark,.006,**paint)

    # Folded corrugated carton, taped on its central flaps
    bx = x+travel
    z = .68+lift
    top = z+1.06
    def carton(a,b,h,w,d,t,color,bevel=.002,tag=2):
        box((bx+a,b,z+h),(w,d,t),color,bevel,tag=tag,rough=.79)
    carton(0,0,.521,1.55,1.32,1.042,'bb8651',.013)
    for sign in (-1,1):
        carton(sign*.389,0,1.05,.771,1.316,.02,'c9965e',.004)
        carton(sign*.762,-.6605,.51,.006,.002,.99,'976738',0)
    carton(0,0,1.061,.188,1.323,.003,'d2a36a',.001,3)
    carton(0,0,1.063,.007,1.32,.001,'a57948',0,3)
    for sign in (-1,1):
        carton(0,sign*.661,.946,.188,.003,.231,'c8975b',.001,3)
    ink = '493b2d'
    def printbox(a,h,w,t,c=ink):
        carton(a,-.662,h,w,.002,t,c,0,5)
    for a in (-.607,-.485):
        printbox(a,.724,.025,.177)
        s.mesh([(bx+a+u,-.6635,z+h) for u,h in
                [(-.059,.792),(.059,.792),(0,.883)]],
               [(0,1,2)],ink,tag=5,smooth=False)
    printbox(-.546,.609,.235,.021)
    printbox(.482,.355,.421,.229,'e0d1b1')
    pos = .301
    for j,w in enumerate(_bars):
        width = w*.005
        if j%2==0:
            carton(pos+width/2,-.664,.366,width,.002,.145,ink,0,5)
        pos += width
    for j in range(5):
        carton(.335+j*.068,-.664,.271,.043,.002,.009,ink,0,5)

    # Pneumatic end effector, two floating spring plungers
    lip = top+.001+gap
    beam = lip+.49-compression
    for sign in (-1,1):
        a = x+sign*.442
        profile = [(0,.174),(.017,.177),(.034,.147),(.065,.107),
                   (.08,.144),(.099,.143),(.122,.098),(.142,.122),
                   (.158,.12),(.185,.073),(.198,.071)]
        verts, faces = [], []
        for j,(h,r) in enumerate(profile):
            for k in range(24):
                u = k*math.pi/12
                verts.append((a+r*math.cos(u),r*math.sin(u),lip+h))
                if j:
                    m = (j-1)*24+k
                    n = (j-1)*24+(k+1)%24
                    faces.extend([(m,n,m+24),(n,n+24,m+24)])
        s.mesh(verts,faces,'202b30',rough=.5,tag=6,smooth=True)
        cyl((a,0,lip+.197),.079,.044,'606f76',16,**alloy)
        cyl((a,0,lip+.287),.041,.171,steel,12,**alloy)
        cyl((a,0,beam-.102),.069,.092,dark,12,**paint)
        points = []
        for j in range(49):
            u = j*math.pi/6
            points.append((a+.057*math.cos(u),.057*math.sin(u),
                           lip+.225+(beam-.154-lip-.225)*j/48))
        s.tube(points,.009,'bcc5c3',n=8,**alloy)
        cyl((a,0,beam+.097),.079,.061,steel,8,**alloy)
        cyl((a,0,beam+.15),.045,.056,'227b91',12,**paint)
        curve([(a,0,beam+.176),(a,0,beam+.47),
               (x+sign*.19,-.13,beam+.49),(x+sign*.15,-.13,beam+.29)],
              .021,'2589a6',rough=.38)
    box((x,0,beam), (1.36,.405,.145),gold,.027,**paint)
    box((x,0,beam+.157),(.57,.39,.17),dark,.023,**paint)
    for a in (-.57,-.31,.31,.57):
        s.fastener((x+a,-.204,beam),(0,-1,0),.031)
    for sign in (-1,1):
        cyl((x+sign*.15,-.13,beam+.263),.043,.055,'abb6b7',8,**alloy)
    cyl((x,0,beam+.285),.191,.088,steel,24,**alloy)
    cyl((x,0,beam+.35),.153,.048,dark,24,**paint)
    cyl((x,0,(beam+.374+4.22)/2),.113,4.22-beam-.374,steel,24,**alloy)
    for sign in (-1,1):
        rod((x+sign*.235,.09,beam+.235),(x+sign*.235,.09,4.22),
            .035,steel,**alloy)
    box((x,0,4.49),(.69,.55,.85),gold,.04,**paint)
    box((x,0,4.067),(.643,.508,.092),dark,.016,**paint)
    cyl((x,0,3.993),.166,.065,'859399',20,**alloy)
    for a in (-.235,.235):
        s.fastener((x+a,-.277,4.178),(0,-1,0),.037)
    s.focus((x,-.15,beam-.19),amount=.38)

def shade(i,rgb,depth,ids,project):
    x,lift,gap,compression,travel = motion(i)
    mask = (ids==2)|(ids==3)
    yy,xx = np.nonzero(mask)
    if len(xx):
        px,py,_ = project(x+travel,0,.68+lift)
        texture = _fiber[(yy-int(round(py)))%768,(xx-int(round(px)))%768]
        texture *= np.where(ids[yy,xx]==3,.38,1.)
        rgb[yy,xx] = np.clip(rgb[yy,xx].astype(np.float32)+texture[:,None],0,255)
    h,w = ids.shape
    noise = _grain if (h,w)==_grain.shape else cv2.resize(_grain,(w,h))
    return np.clip(rgb.astype(np.float32)+noise[:,:,None],0,255).astype(np.uint8)
