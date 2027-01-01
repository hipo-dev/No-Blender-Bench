"""V15: optional advected wisps, batched normals, per-lane exact transport reuse."""
import json,sys,math,io,struct,os,mmap,subprocess as sp,random,time
from pathlib import Path
import numpy as np,cv2 as cv
import engine as host
from engine import N,stride,glyph
from studio14 import Assembly

class Studio(Assembly):
 def plume(self,source,age,height,wind=0.,spread=1.,density=1.,curl=1.,duration=None):
  if age>0 and height>0:
   self.plumes.append((np.asarray(source,float),float(age),(height,wind,spread,density,curl,duration)))

 def vapor(self,rgb,dep,source,t,config):
  height,wind,spread,density,curl,duration=config
  lo=max(0,t-duration) if duration is not None else 0
  rise=1.95
  hi=min(t,rise)
  if hi<=lo:return
  a=np.linspace(lo,hi,400,dtype=np.float32)[:,None]
  born=t-a;u=a/rise
  phase=4.6*a-2.6*t+.72*np.sin(3.4*born)
  eddy=8.7*a-3.7*t+.86*np.sin(phase)
  # Wind is strongest for the first emitted material. Keep the foot pinned.
  advect=wind*np.exp(-1.75*born)*(-np.expm1(-2.8*a))/2.8
  cx=advect+curl*u*(.071*np.sin(phase)+.045*np.sin(eddy))
  cz=u+curl*u*(.032*np.cos(phase)+.025*np.cos(eddy))
  v=np.linspace(-1,1,23,dtype=np.float32)[None,:]
  theta=7.9*a-3.6*t+1.4*np.sin(phase)+v*(1.35+2.4*u)
  w=(.002+.014*u+.070*u**1.8)*spread
  X=cx+w*(v*np.cos(theta)+.25*np.sin(2*theta+v))
  Y=w*v*np.sin(theta)+.03*u*np.sin(6*a-t)
  Z=cz+w*(.5*v*np.sin(theta)+.22*np.cos(theta*1.7))
  px,py,pz=self.project(source[0]+height*X,source[1]+height*Y,source[2]+height*Z)
  x=np.floor(px).astype(np.int32);y=np.floor(py).astype(np.int32)
  valid=(x>=0)&(x<N-1)&(y>=0)&(y<N-1)
  if not valid.any():return
  x=x[valid];y=y[valid];dx=px[valid]-x;dy=py[valid]-y
  top=max(0,y.min()-28);bottom=min(N,y.max()+29)
  left=max(0,x.min()-28);right=min(N,x.max()+29)
  scale=N*height/self.span
  mass=(1-u**2)*np.clip(12*born+.14,0,1)*(.38+.62*np.cos(1.45*v)**2)
  mass*=1+.44*np.exp(-((born-.21)/.19)**2)
  mass*=density*scale*(hi-lo)/(rise*399*23)*1.96
  mass=mass[valid]*(dep[y,x]+.015>pz[valid])
  layer=np.zeros((bottom-top,right-left),np.float32)
  for a,b,k in [(0,0,(1-dx)*(1-dy)),(0,1,(1-dx)*dy),(1,0,dx*(1-dy)),(1,1,dx*dy)]:
   np.add.at(layer,(y-top+b,x-left+a),mass*k)
  fine=cv.GaussianBlur(layer,(0,0),float(np.clip(.0032*scale,1,2.3)))
  soft=cv.GaussianBlur(layer,(0,0),float(np.clip(.010*scale,2.4,7.)))
  opacity=-np.expm1(-(.62*fine+.38*soft))
  region=rgb[top:bottom,left:right];tint=np.array([199,211,222],np.float32)
  region[:]=np.clip(region+(tint-region)*opacity[...,None],0,255).astype(np.uint8)

 def send(self,i,p):
  # Batch vertex and face work without merging vertices across part boundaries.
  count=sum(len(x[2]) for x in self.parts)
  assert 1<count<=1000000 and len(self.tags)==len(self.parts)
  mats=np.zeros((512,6),'<f4');mats[8]=self.bg
  for c,k in self.colors.items():mats[k]=c[:6]
  coats=np.zeros((512,7),'<f4')
  for k,arr in self.coats.items():coats[k]=arr
  data=np.empty((count,20),'<f4')
  offset=0;idx=0
  lengths=[len(x[2]) for x in self.parts]
  verts=np.concatenate([x[1] for x in self.parts])
  faces=np.concatenate([x[2] for x in self.parts])
  for (m,v,f,_,smooth),tag in zip(self.parts,self.tags):
   end=idx+len(f)
   faces[idx:end]+=offset
   data[idx:end,18:]=[m,tag]
   idx=end;offset+=len(v)
  sm=np.repeat([bool(x[4])for x in self.parts],lengths)
  pts=verts[faces]
  n=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
  data[:,:9]=pts.reshape(-1,9)
  normals=data[:,9:18].reshape(-1,3,3)
  if np.any(sm):
   sf=faces if sm.all() else faces[sm]
   sn=n if sm.all() else n[sm]
   vn=np.zeros_like(verts)
   for j in range(3):np.add.at(vn,sf[:,j],sn)
   vn/=np.maximum(np.linalg.norm(vn,axis=-1,keepdims=True),1e-12)
   normals[sm]=vn[sf]
  if not sm.all():
   fn=n[~sm]
   fn/=np.maximum(np.linalg.norm(fn,axis=-1,keepdims=True),1e-12)
   normals[~sm]=fn[:,None,:]
  assert np.isfinite(data).all() and np.isfinite(mats).all()
  p.write(struct.pack('<ii7f',i,count,*self.eye,*self.target,self.span))
  p.write(mats);p.write(coats);p.write(struct.pack('<i',len(self.marks)))
  for slot,(f,t,mark) in self.marks.items():
   p.write(struct.pack('<ii6f',slot,2 if mark=='dots' else 1,*f,*t));p.write(glyph(mark))
  p.write(data)
  return count

def frames(rank,workers,schedule,buffer,notify,ns):
 stats=[]
 fd=os.memfd_create('film');os.ftruncate(fd,9*N*N)
 film=mmap.mmap(fd,9*N*N)
 color=np.frombuffer(film,np.uint8,stride).reshape(N,N,3)
 dep=np.frombuffer(film,'<f4',N*N,stride).reshape(N,N)
 ids=np.frombuffer(film,'<u2',N*N,7*N*N).reshape(N,N)
 dep.setflags(write=False);ids.setflags(write=False)
 with sp.Popen([str(__import__("pathlib").Path(__file__).resolve().with_name("v13")),str(fd)],pass_fds=(fd,),stdin=sp.PIPE,stdout=sp.PIPE) as p:
  rig=Studio();ns['scene'](0,rig)
  fixed=(*rig.target,rig.span)
  p.stdin.write(struct.pack("<4f",*fixed))
  last=None
  for j in range(rank,len(schedule),workers):
   i=schedule[j];random.seed(17);np.random.seed(17)
   t=time.monotonic();s=Studio();s.initial=rig.origins;ns['scene'](i,s);s.rig=fixed
   writer=io.BytesIO();size=s.send(i,writer);packet=writer.getvalue()
   # Frame index is only a protocol counter in the baked-motion tracer.
   # Compare ALL remaining bytes. No caching of the agent's shade() output.
   reuse=last is not None and memoryview(last)[4:]==memoryview(packet)[4:]
   if not reuse:
    p.stdin.write(packet);p.stdin.flush();last=packet
   u=time.monotonic()
   if not reuse and p.stdout.read(1)!=b'R':raise RuntimeError('tracer did not produce frame')
   rgb=cv.cvtColor(color,cv.COLOR_BGR2RGB);w=time.monotonic()
   base=rgb[::8,::8].copy()
   out=np.asarray(ns['shade'](i,rgb,dep,ids,s.project))
   assert out.shape==rgb.shape and (out.dtype==np.uint8 or np.isfinite(out).all())
   out=np.require(out if out.dtype==np.uint8 else out.clip(0,255),dtype=np.uint8,requirements=['C','W'])
   out=s.finish(out,dep,ids)
   stats.append([i,size,len(s.parts)-1,u-t,w-u,time.monotonic()-w,float(np.count_nonzero(ids)/ids.size),float(cv.absdiff(base,out[::8,::8]).mean()),int(reuse)])
   np.frombuffer(buffer,np.uint8,stride,j*stride)[:]=out.reshape(-1)
   os.write(notify,b'1')
  p.stdin.close()
  assert p.wait()==0
 Path(f'time-{rank}.json').write_text(json.dumps(stats))

if __name__=='__main__':
 host.frames=frames
 host.Canvas=Studio
 host.run(False)
