"""Runs under an unprivileged, isolated account, including both scene hooks."""
import sys,struct,subprocess as sp,time,random,json
import numpy as np, cv2
import scene as g
import ctypes as ct
optics=ct.CDLL(str(__import__("pathlib").Path(__file__).resolve().with_name("optics.so")))
optics.glass.argtypes=[ct.c_void_p]*4
optics.glass.restype=None
from pathlib import Path
N=1024
import os, mmap, traceback
def material(c,metal=0,rough=.36,emit=0):
 h=c.lstrip('#')
 if len(h)==3:h=''.join(x*2 for x in h)
 assert len(h)==6
 return tuple((x/255)**2.2 for x in bytes.fromhex(h))+(float(metal),max(.025,float(rough)),float(emit))
from functools import lru_cache
@lru_cache(1)
def far_lights():
 rng=np.random.default_rng(113)
 image=np.zeros((N,N),np.float32)
 for i in range(24):
  x=int(rng.integers(0,N));y=int(rng.integers(0,N*2//3))
  cv2.circle(image,(x,y),int(rng.integers(6,35)),float(rng.uniform(.09,.64)),-1)
 return cv2.GaussianBlur(image,(0,0),4.5)
@lru_cache(3)
def canopy(dark,light,seed):
 # Layered, seeded apertures. No dependence on frame or process number.
 rng=np.random.default_rng(seed)
 sky=np.zeros((256,256,3),np.float32)
 c0=np.array(list(bytes.fromhex(dark.lstrip('#'))),np.float32)
 c1=np.array(list(bytes.fromhex(light.lstrip('#'))),np.float32)
 sky[:]=c0
 for count,lo,hi,blur in [(90,14,60,15),(100,4,25,5),(46,2,12,1.5)]:
  layer=sky.copy()
  for j in range(count):
   x,y=map(int,rng.integers(-25,281,2));a=int(rng.integers(lo,hi))
   t=rng.uniform(.02,.95)*(1.04-.63*y/256)
   col=c0+(c1-c0)*t
   if j%6==0:col=col*1.36+18
   cv2.ellipse(layer,(x,y),(a,int(a*rng.uniform(.64,1))),float(rng.uniform(0,180)),0,360,tuple(map(float,col)),-1)
  sky=cv2.addWeighted(sky,.46,cv2.GaussianBlur(layer,(0,0),blur),.54,0)
 return cv2.resize(sky.clip(0,255).astype(np.uint8),(N,N),interpolation=cv2.INTER_CUBIC)
# Real-world markings are material attributes. Numbers are determined from
# the finish, never by inspecting the output of a comparison renderer.
POOL=os.environ.get('STUDIO_MARKS','plain')=='pool'
PALETTE=('efbf17','174890','b51d2b','5d3473','eb7020','16603a','70252a','161617')
def ball_identity(color,band):
 rgb=np.array(list(bytes.fromhex((band or color).lstrip('#'))),float)
 if band is None and min(rgb)>177 and np.ptp(rgb)<51:return 'dots'
 palette=np.array([list(bytes.fromhex(h))for h in PALETTE[:7 if band else 8]])
 return str(int(np.argmin(((palette-rgb)**2).sum(1)))+(9 if band else 1))

@lru_cache(96)
def glyph(text):
 im=np.zeros((192,192),np.uint8)
 if text!='dots':
  assert 1<=len(text)<=4 and text.isascii() and text.isalnum()
  font=cv2.FONT_HERSHEY_DUPLEX
  (w,h),_=cv2.getTextSize(text,font,1,2)
  scale=min(139/w,97/h)
  thick=max(2,round(1.53*scale))
  (w,h),_=cv2.getTextSize(text,font,scale,thick)
  cv2.putText(im,text,((192-w)//2,96+h//2),font,scale,255,thick,cv2.LINE_AA)
  if text in ('6','9'):cv2.line(im,(68,155),(124,155),255,6,cv2.LINE_AA)
 return cv2.resize(im,(96,96),interpolation=cv2.INTER_AREA).tobytes()

def orientation(face,up,displacement,r):
 # No-slip rotation for straight planar translation, with no independent spin.
 f=g.unit(np.asarray(face,float))
 t=np.asarray(up,float);t=g.unit(t-f*np.dot(t,f))
 if np.linalg.norm(t)<.5:raise ValueError("parallel decal axes")
 if displacement is not None:
  x,y=displacement[:2];d=np.hypot(x,y)
  if d>1.e-10:
   a=np.array([-y,x,0])/d
   c=np.cos(d/r);sn=np.sin(d/r)
   def move(v):return c*v+sn*np.cross(a,v)+(1-c)*np.dot(a,v)*a
   f,t=move(f),move(t)
 return f,t

class Canvas(g.Scene):
 def __init__(self):
  self.tags=[0];self.colors={};super().__init__(1)
  self.stage('283949')
  self.focus_point=None;self.aperture=.65;self.glasses=[];self.coats={};self.plumes=[];self.pinlights=[]
  self.plate=None;self.origins=[];self.marks={};self.initial=[]
 def backdrop(self,dark='173c2c',light='c3d682',seed=17):
  self.stage(None);self.plate=canopy(dark,light,seed)
 def plane(self,color='315648',grain=.02):
  self.stage(None);self.bg=material(color,float(np.clip(grain,0,.06)),1.)
  self.add(8,g.I,[(-50,-50,0),(50,-50,0),(50,50,0),(-50,50,0)],[(0,1,2),(0,2,3)])
  self.parts.insert(0,self.parts.pop());self.tags.insert(0,0)
 def glass(self,center,radius,solid=False,ior=1.5):
  assert radius>0 and 1<ior<3
  self.glasses.append((center,radius,ior,float(solid)))
 def focus(self,point,amount=1.):
  self.focus_point=point;self.aperture=float(np.clip(amount,0,2))
 def resin(self,center,radius,color,band=None,axis=(0,0,1),*,mark=None,face=None,travel=None):
  idx=len(self.origins)
  self.origins.append(np.array(center,float))
  auto=POOL and mark is None
  if auto:
   mark=ball_identity(color,band)
   if idx<len(self.initial):travel=self.origins[idx]-self.initial[idx]
  if mark:
   if auto:
    # A fixed world-space presentation, not a camera-facing billboard.
    face=(-.38,-.84,.38);axis=(.15,.26,1.)
   f,t=orientation(face if face is not None else (0,-1,0),axis,travel,radius)
   axis=t
  # One slot per distinct sphere, including the rotating world normal.
  m=10+len(self.colors)
  self.colors[material(color,0,.115,0)+(m,)]=m
  if mark:self.marks[m]=(f,t,str(mark))
  self.coats[m]=[*g.unit(np.array(axis,float)),*material(band or color)[:3],.525 if band else -1.]
  self.tags.append(65535)
  super().ball(m,g.P(*center),radius,n=88)
 def plume(self,source,age,height):
  if age>0 and height>0:self.plumes.append((np.asarray(source,float),float(age),float(height)))
 def bokeh(self,color='ffce97',strength=.5):
  self.pinlights.append((color,float(strength)))
 def vapor(self,rgb,dep,source,t,height):
  # Advect several slightly separated strands with a shared rolling eddy.
  # Fractional pixel splats preserve integrated density at low velocities.
  rise=1.95
  age=np.linspace(0,min(t,rise),360,dtype=np.float32)
  h=age/rise;born=t-age
  shape=np.sin(h*8-2.4*born+.55*np.sin(5*h+born))
  x=.077*h**.78*shape+.047*h+.022*h*np.sin(21*h-3*born)
  y=.038*h*np.cos(9*h-1.6*born)
  z=h+.021*h*np.sin(13*h-1.5*born)
  f=np.arange(7)[:,None]*2*np.pi/7
  coil=f+17*h+1.8*born
  width=.001+.015*h**1.17
  px,py,pz=self.project(source[0]+height*(x+width*np.cos(coil)),source[1]+height*(y+width*np.sin(coil)),source[2]+height*(z+.46*width*np.cos(coil+.4)))
  px=px.ravel();py=py.ravel();pz=pz.ravel()
  u=px.astype(int);v=py.astype(int)
  keep=(u>=0)&(v>=0)&(u<N-1)&(v<N-1)
  if not keep.any():return
  top=max(0,v[keep].min()-46);bottom=min(N,v[keep].max()+47)
  left=max(0,u[keep].min()-46);right=min(N,u[keep].max()+47)
  region=np.s_[top:bottom,left:right]
  x0=u-left;y0=v-top;dx=px-u;dy=py-v
  layer=np.zeros((bottom-top,right-left),np.float32)
  scale=N*height/self.span
  density=np.minimum(1,born*8+.12)*(1-h**2)*np.clip(1-.09*born,.53,1)
  density*=np.clip(1-h*.68+.15,.04,1)
  strength=(.88+.20*np.cos(1.6*coil+4*born))*density
  mass=(strength*(scale*min(t/rise,1)/359)*1.36*(1+2.4*h)/7).ravel()
  sigma=np.tile(np.clip(scale*(.0038+.016*h**1.5),.94,11),7)
  occ=dep[region]
  for idx,blur in enumerate((1.35,2.55,4.5,8.)):
   # Linear interpolation across octave bands avoids visible width transitions.
   weights=np.interp(sigma,[1.35,2.55,4.5,8.],np.eye(4)[idx])
   ok=keep&(weights>0)
   if not ok.any():continue
   tmp=np.zeros_like(layer)
   for a,b,q in [(0,0,(1-dx)*(1-dy)),(1,0,dx*(1-dy)),(0,1,(1-dx)*dy),(1,1,dx*dy)]:
    np.add.at(tmp,(y0[ok]+b,x0[ok]+a),(q*weights*mass)[ok])
   kernel=cv2.GaussianBlur(tmp,(0,0),blur)
   layer+=kernel*(occ+.015>np.median(pz[ok]))
  opacity=1-np.exp(-layer)
  patch=rgb[region].astype(np.float32)
  rgb[region]=np.clip(patch+(np.array([206,219,231],np.float32)-patch)*opacity[...,None],0,255).astype(np.uint8)
 def finish(self,rgb,dep,ids):
  if self.plate is not None:
   cv2.copyTo(self.plate,(ids==0).astype(np.uint8),rgb)
  for color,amount in self.pinlights:
   mask=far_lights()
   tint=np.array(material(color)[:3],np.float32)**(1/2.2)*255
   mix=np.clip(mask*amount,0,.83)*(ids==0)
   rgb=cv2.blendLinear(rgb,np.broadcast_to(tint.astype(np.uint8),rgb.shape).copy(),1-mix,mix)

  for center,r,eta,solid in sorted(self.glasses,key=lambda a:-self.project(*a[0])[2]):
   cfg=np.array([*self.eye,*self.target,*center,r,self.span,eta,solid,*self.rig],np.float32)
   assert cfg.shape==(17,) and np.isfinite(cfg).all()
   dst=rgb.copy()
   optics.glass(rgb.ctypes.data,dst.ctypes.data,dep.ctypes.data,cfg.ctypes.data)
   rgb=dst
  if self.aperture>0:
   pt=self.target if self.focus_point is None else self.focus_point
   z=self.project(*pt)[2]
   # Depth-aware focal falloff with a sharp protected foreground silhouette.
   coc=np.abs(dep-z)*(5*self.aperture/self.span)
   if self.glasses:
    for c,r,_,_ in self.glasses:
     x,y,d=self.project(*c);rad=N*r/self.span
     cv2.circle(coc,(round(x),round(y)),round(rad),.17,-1)
   w=cv2.GaussianBlur(np.minimum(coc,2.6),(5,5),.85)
   a=np.clip((w-.24)*.82,0,1);b=np.clip((w-1.30)*.74,0,1)
   mid=cv2.GaussianBlur(rgb,(7,7),1.05)
   far=cv2.GaussianBlur(rgb,(13,13),2.32)
   rgb=cv2.blendLinear(cv2.blendLinear(rgb,mid,1-a,a),far,1-b,b)
  for source,t,h in self.plumes:self.vapor(rgb,dep,source,t,h)
  return rgb
 def camera(self,eye=(2.3,-12,5.55),target=(0,0,1.72),span=5.32):
  self.eye,self.target,self.span=eye,target,span
 def stage(self,color):
  if color is None:
   if self.parts and self.parts[0][0]==8:self.parts.pop(0);self.tags.pop(0)
  else:self.bg=material(color,.05,.54)
 def add(self,m,T,V,F,g0=None,sm=True):
  V=g.transform(g.pos(T),np.asarray(V,float));F=np.asarray(F,np.int32)
  assert 0<=m<512 and np.isfinite(V).all() and F.min()>=0 and F.max()<len(V)
  self.parts.append((m,V,F,g0,sm))
 def options(self,color,tag=1,metal=0,rough=.36,emit=0,rot=(0,0,0),smooth=True,bevel=.015,n=24,wax=False):
  self.tags.append(int(tag))
  assert 1<=int(tag)<=65534
  key=material(color,metal,rough,emit)
  m=self.colors.setdefault(key+('wax',) if wax else key,10+len(self.colors))
  if wax:self.coats[m]=[0.,0.,0.,0.,0.,0.,-2.]
  return m,np.radians(rot),max(4,int(n)),bevel,smooth
 def box(self,center,size_xyz,color,**kw):
  m,r,n,b,_=self.options(color,**kw)
  super().box(m,g.P(*center,*r),size_xyz,b=b)
 def ball(self,center,radius,color,**kw):
  m,r,n,b,_=self.options(color,**kw)
  super().ball(m,g.P(*center,*r),radius,n=n)
 def cyl(self,center,radius,height,color,**kw):
  m,r,n,b,_=self.options(color,**kw)
  super().cyl(m,g.P(*center,*r),radius,height,n=n,b=b)
 def ring(self,center,major_radius,minor_radius,color,**kw):
  m,r,n,b,_=self.options(color,**kw)
  super().ring(m,g.P(*center,*r),major_radius,minor_radius,n=n)
 def rod(self,start,end,radius,color,**kw):
  m,r,n,b,_=self.options(color,**kw)
  a,c=map(np.asarray,(start,end))
  super().cyl(m,g.axis(a,c),radius,np.linalg.norm(a-c),n=n,b=b)
 def tube(self,points_xyz,radius,color,**kw):
  m,r,n,b,_=self.options(color,**kw)
  super().line(m,points_xyz,radius,n=n)
 def mesh(self,vertices_xyz,triangle_indices,color,**kw):
  m,r,n,b,sm=self.options(color,**kw)
  self.add(m,g.I,vertices_xyz,triangle_indices,sm=sm)
 def project(self,x,y,z):
  f=g.unit(np.subtract(self.target,self.eye));r=g.unit(np.cross(f,[0,0,1]));up=np.cross(r,f)
  v=[np.subtract(a,b)for a,b in zip((x,y,z),self.eye)]
  dot=lambda w:sum(a*b for a,b in zip(v,w))
  return N*(.5+dot(r)/self.span),N*(.5-dot(up)/self.span),dot(f)
 def send(self,i,p):
  mats=np.zeros((512,6),'<f4');mats[8]=self.bg
  for c,k in self.colors.items():mats[k]=c[:6]
  coats=np.zeros((512,7),'<f4')
  for k,arr in self.coats.items():coats[k]=arr
  count=sum(len(x[2]) for x in self.parts)
  assert 1<count<=1000000 and len(self.tags)==len(self.parts)
  data=np.empty((count,20),'<f4')
  a=0
  for (m,v,f,_,smooth),tag in zip(self.parts,self.tags):
   t=v[f];normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
   if smooth:
    vv=np.zeros_like(v)
    for j in range(3):np.add.at(vv,f[:,j],normal)
    vv/=np.maximum(np.linalg.norm(vv,axis=-1,keepdims=True),1e-12)
    normal=vv[f]
   else:
    normal/=np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),1e-12)
    normal=np.broadcast_to(normal[:,None,:],t.shape)
   b=a+len(f)
   data[a:b,:9]=t.reshape(-1,9);data[a:b,9:18]=normal.reshape(-1,9);data[a:b,18:]=[m,tag];a=b
  assert np.isfinite(data).all() and np.isfinite(mats).all()
  p.write(struct.pack('<ii7f',i,count,*self.eye,*self.target,self.span))
  p.write(mats);p.write(coats);p.write(struct.pack('<i',len(self.marks)))
  for slot,(f,t,mark) in self.marks.items():
   p.write(struct.pack('<ii6f',slot,2 if mark=='dots' else 1,*f,*t))
   p.write(glyph(mark))
  p.write(data);p.flush()
  return count
# OpenCV caps each dimension at 32766 even when only sampling a vector.
# Partition the *output coordinates*, leaving source, border and interpolation untouched.
def enable_tiled_sampling():
 remap=cv2.remap
 def tiled(src,map1,map2,*args,**kw):
  if map1.shape[0]<32767:return remap(src,map1,map2,*args,**kw)
  return np.concatenate([remap(src,map1[j:j+16384],None if map2 is None else map2[j:j+16384],*args,**kw)
                         for j in range(0,len(map1),16384)],axis=0)
 cv2.remap=tiled
stride=N*N*3
def initialize(code):
 enable_tiled_sampling()
 cv2.setNumThreads(1)
 ns={'__name__':'submission'}
 random.seed(17);np.random.seed(17)
 exec(compile(code,'submission.py','exec'),ns)
 return ns

def frames(rank,workers,schedule,buffer,notify,ns):
 stats=[]
 fd=os.memfd_create('film')
 os.ftruncate(fd,9*N*N)
 film=mmap.mmap(fd,9*N*N)
 color=np.frombuffer(film,np.uint8,stride).reshape(N,N,3)
 dep=np.frombuffer(film,'<f4',N*N,stride).reshape(N,N)
 ids=np.frombuffer(film,'<u2',N*N,7*N*N).reshape(N,N)
 dep.setflags(write=False);ids.setflags(write=False)
 with sp.Popen([str(__import__("pathlib").Path(__file__).resolve().with_name("v13")),str(fd)],pass_fds=(fd,),stdin=sp.PIPE,stdout=sp.PIPE) as p:
  rig=Canvas();ns['scene'](0,rig)
  fixed=(*rig.target,rig.span)
  p.stdin.write(struct.pack('<4f',*fixed))
  for j in range(rank,len(schedule),workers):
   i=schedule[j]
   random.seed(17);np.random.seed(17)
   t=time.monotonic();s=Canvas();s.initial=rig.origins;ns['scene'](i,s)
   s.rig=fixed
   size=s.send(i,p.stdin);u=time.monotonic()
   if p.stdout.read(1)!=b'R':raise RuntimeError('tracer did not produce frame')
   rgb=cv2.cvtColor(color,cv2.COLOR_BGR2RGB)
   w=time.monotonic()
   base=rgb[::8,::8].copy()
   out=np.asarray(ns['shade'](i,rgb,dep,ids,s.project))
   assert out.shape==rgb.shape and (out.dtype==np.uint8 or np.isfinite(out).all())
   out=np.require(out if out.dtype==np.uint8 else out.clip(0,255),dtype=np.uint8,requirements=['C','W'])
   out=s.finish(out,dep,ids)
   stats.append([i,size,len(s.parts)-1,u-t,w-u,time.monotonic()-w,float(np.count_nonzero(ids)/ids.size),float(cv2.absdiff(base,out[::8,::8]).mean())])
   np.frombuffer(buffer,np.uint8,stride,j*stride)[:]=out.reshape(-1)
   os.write(notify,b'1')
  p.stdin.close()
  assert p.wait()==0
 Path(f'time-{rank}.json').write_text(json.dumps(stats))

def run(pre):
 code=sys.stdin.read()
 schedule=[0,23,47,71,95,119] if pre else list(range(120))
 workers=min(len(schedule),int(os.getenv('V13_LANES','12')))
 assert 1<=workers<=16
 buffer=mmap.mmap(-1,len(schedule)*stride)
 ns=initialize(code)
 jobs=[];sheet=[]
 for rank in range(workers):
  r,w=os.pipe()
  pid=os.fork()
  if pid==0:
   os.close(r)
   try:frames(rank,workers,schedule,buffer,w,ns)
   except BaseException:
    traceback.print_exc();os._exit(1)
   os._exit(0)
  os.close(w);jobs.append((pid,r))
 if not pre:
  ff=sp.Popen(['ffmpeg','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1024x1024','-r','24','-i','-','-an','-c:v','libx264','-threads','4','-crf','13','-pix_fmt','yuv420p','-movflags','+faststart','movie.mp4'],stdin=sp.PIPE)
 for j,i in enumerate(schedule):
  assert os.read(jobs[j%workers][1],1)==b'1',('frame failed',i)
  frame=np.frombuffer(buffer,np.uint8,stride,j*stride).reshape(N,N,3)
  if pre:sheet.append(cv2.resize(frame[:,:,::-1],(384,384),interpolation=cv2.INTER_AREA))
  else:ff.stdin.write(frame)
 stats=[]
 for k,(pid,r) in enumerate(jobs):
  assert os.waitpid(pid,0)[1]==0
  os.close(r);stats.extend(json.loads(Path(f'time-{k}.json').read_text()))
 if pre:assert cv2.imwrite('sheet.jpg',np.vstack([np.hstack(sheet[:3]),np.hstack(sheet[3:])]))
 else:ff.stdin.close();assert ff.wait()==0
 Path('stats.json').write_text(json.dumps(sorted(stats)))
if __name__=='__main__':run(sys.argv[1]=='pre')
